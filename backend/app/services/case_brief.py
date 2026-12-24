"""Pre-trial case brief generation, versioning, editing, and stale tracking (R6, L4)."""

from datetime import UTC, date, datetime

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import asc, desc, func, select, update
from sqlalchemy.orm import Session

from app.models import (
    Analysis,
    Case,
    CaseAuthority,
    CaseBrief,
    CaseEvidence,
    CaseNote,
    CaseTask,
    Clause,
    Deadline,
    Document,
    Hearing,
    LawChunk,
    User,
)
from app.schemas.analysis import OutputLanguage, RiskLevel
from app.schemas.lawyer import (
    BriefAuthorityItem,
    BriefEvidenceItem,
    BriefNoteItem,
    BriefSource,
    BriefTaskItem,
    CaseBriefData,
    CaseBriefHeader,
    CaseBriefResponse,
    ChronologyItem,
    RiskIssueItem,
    SourcedStatement,
)
from app.services.analysis import extract_json_payload, get_pii_mapping, normalize_output_language
from app.services.llm import LLMError, LLMProvider
from app.services.llm_usage import llm_usage_context
from app.services.pii import mask_pii, restore_pii
from app.services.prompts import load_prompt

BRIEF_DISCLAIMER_BY_LANG: dict[str, str] = {
    "en": "AI-assisted summary. Verify against the original documents before relying on it.",
    "te": (
        "AI సహాయంతో రూపొందించిన సారాంశం. దీనిపై ఆధారపడే ముందు మూల పత్రాలతో తప్పనిసరిగా సరిచూసుకోండి."
    ),
}
_LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "te": "Telugu (తెలుగు)",
}


class _RawStatement(BaseModel):
    text: str
    source_ids: list[str] = Field(default_factory=list)


class _RawChronologyItem(BaseModel):
    date: str | None = None
    text: str
    source_ids: list[str] = Field(default_factory=list)


class _RawRiskItem(BaseModel):
    risk_level: RiskLevel = "yellow"
    text: str
    source_ids: list[str] = Field(default_factory=list)


class _BriefLLMOutput(BaseModel):
    snapshot: list[_RawStatement] = Field(default_factory=list)
    key_facts: list[_RawStatement] = Field(default_factory=list)
    chronology: list[_RawChronologyItem] = Field(default_factory=list)
    claims_and_amounts: list[_RawStatement] = Field(default_factory=list)
    risks_and_issues: list[_RawRiskItem] = Field(default_factory=list)
    verify_points: list[_RawStatement] = Field(default_factory=list)
    disclaimer: str = ""


def mark_case_brief_stale(db: Session, case_id: str) -> None:
    """Flag existing case briefs as stale when documents, notes, or hearings change."""
    db.execute(
        update(CaseBrief)
        .where(CaseBrief.case_id == case_id, CaseBrief.is_stale.is_(False))
        .values(is_stale=True)
    )


def case_brief_to_response(row: CaseBrief) -> CaseBriefResponse:
    """Convert a CaseBrief ORM row into its validated API response schema."""
    return CaseBriefResponse(
        id=row.id,
        case_id=row.case_id,
        version=row.version,
        generated_at=row.generated_at,
        edited_by_user=row.edited_by_user,
        is_stale=row.is_stale,
        brief=CaseBriefData.model_validate(row.brief_json),
    )


def get_latest_case_brief(db: Session, case_id: str) -> CaseBrief | None:
    """Return the highest-version stored brief for a case, or None."""
    return db.scalar(
        select(CaseBrief)
        .where(CaseBrief.case_id == case_id)
        .order_by(desc(CaseBrief.version), desc(CaseBrief.generated_at))
        .limit(1)
    )


def _resolve_sources(
    source_ids: list[str],
    registry: dict[str, BriefSource],
) -> list[BriefSource]:
    resolved: list[BriefSource] = []
    seen: set[str] = set()
    for raw_id in source_ids:
        key = str(raw_id).strip().strip("[]").upper()
        if key in registry and key not in seen:
            seen.add(key)
            resolved.append(registry[key])
    return resolved


def _build_header(case: Case, hearings: list[Hearing]) -> CaseBriefHeader:
    today = date.today()
    future_dates = [h.hearing_date for h in hearings if h.hearing_date >= today]
    next_date = min(future_dates) if future_dates else None
    days_left = (next_date - today).days if next_date is not None else None
    return CaseBriefHeader(
        case_id=case.id,
        title=case.title,
        case_number=case.case_number,
        court=case.court,
        client_name=case.client_name,
        opposite_party=case.opposite_party,
        stage=case.stage,
        status=case.status,
        next_hearing_date=next_date.isoformat() if next_date else None,
        days_to_next_hearing=days_left,
    )


def _collect_case_context(
    db: Session,
    case: Case,
    owner_id: str,
) -> tuple[
    list[str],
    dict[str, BriefSource],
    dict[str, str],
    CaseBriefData,
]:
    """Compose deterministic sourced records from existing DB analyses, clauses, and case data."""
    docs = list(
        db.scalars(
            select(Document)
            .where(Document.user_id == owner_id, Document.case_ref == case.id)
            .order_by(asc(Document.created_at))
        ).all()
    )
    doc_ids = [d.id for d in docs]
    doc_by_id = {d.id: d for d in docs}

    hearings = list(
        db.scalars(
            select(Hearing).where(Hearing.case_id == case.id).order_by(asc(Hearing.hearing_date))
        ).all()
    )
    tasks = list(
        db.scalars(
            select(CaseTask)
            .where(CaseTask.case_id == case.id, CaseTask.done.is_(False))
            .order_by(asc(CaseTask.due_date))
        ).all()
    )
    notes = list(
        db.scalars(
            select(CaseNote)
            .where(CaseNote.case_id == case.id)
            .order_by(desc(CaseNote.updated_at))
            .limit(10)
        ).all()
    )
    evidence_rows = list(
        db.scalars(select(CaseEvidence).where(CaseEvidence.case_id == case.id)).all()
    )
    authority_rows = list(
        db.execute(
            select(CaseAuthority, LawChunk)
            .join(LawChunk, LawChunk.id == CaseAuthority.law_chunk_id)
            .where(CaseAuthority.case_id == case.id)
        ).all()
    )
    clauses = (
        list(
            db.scalars(
                select(Clause)
                .where(Clause.document_id.in_(doc_ids))
                .order_by(asc(Clause.document_id), asc(Clause.page_no), asc(Clause.clause_no))
            ).all()
        )
        if doc_ids
        else []
    )
    clause_by_id = {c.id: c for c in clauses}

    combined_map: dict[str, str] = {}
    for doc in docs:
        combined_map.update(get_pii_mapping(db, doc.id))

    source_lines: list[str] = []
    registry: dict[str, BriefSource] = {}
    seq = 1

    def register(source: BriefSource, raw_text: str, label: str) -> str:
        nonlocal seq, combined_map
        sid = f"S{seq}"
        seq += 1
        masked = mask_pii(raw_text.strip()[:500], existing_mapping=combined_map)
        combined_map = masked.mapping
        tagged = source.model_copy(update={"source_id": sid})
        registry[sid] = tagged
        source_lines.append(f"[{sid}] ({label}) {masked.masked_text}")
        return sid

    det_snapshot: list[SourcedStatement] = []
    det_key_facts: list[SourcedStatement] = []
    det_chronology: list[ChronologyItem] = []
    det_claims: list[SourcedStatement] = []
    det_risks: list[RiskIssueItem] = []
    det_verify: list[SourcedStatement] = []

    # 1. Existing analyses per document (compose from stored analyses first).
    for doc in docs:
        analysis = db.scalar(
            select(Analysis)
            .where(Analysis.document_id == doc.id)
            .order_by(desc(Analysis.created_at))
            .limit(1)
        )
        if analysis is None:
            continue
        summary_json = analysis.summary_json or {}
        purpose = str(summary_json.get("purpose") or summary_json.get("overview") or "").strip()
        if purpose:
            sid = register(
                BriefSource(
                    source_kind="analysis",
                    document_id=doc.id,
                    document_title=doc.title,
                    page_no=1,
                    clause_no=None,
                    ref_id=analysis.id,
                ),
                purpose,
                f"Analysis of {doc.title}",
            )
            if len(det_snapshot) < 5:
                det_snapshot.append(SourcedStatement(text=purpose, sources=[registry[sid]]))
            det_key_facts.append(SourcedStatement(text=purpose, sources=[registry[sid]]))
        for amt in list(summary_json.get("amounts") or [])[:5]:
            amt_text = str(amt).strip()
            if amt_text:
                sid = register(
                    BriefSource(
                        source_kind="analysis",
                        document_id=doc.id,
                        document_title=doc.title,
                        page_no=1,
                        ref_id=analysis.id,
                    ),
                    amt_text,
                    f"Amount in {doc.title}",
                )
                det_claims.append(SourcedStatement(text=amt_text, sources=[registry[sid]]))
        for pen in list(summary_json.get("penalties") or [])[:5]:
            pen_text = str(pen).strip()
            if pen_text:
                sid = register(
                    BriefSource(
                        source_kind="analysis",
                        document_id=doc.id,
                        document_title=doc.title,
                        page_no=1,
                        ref_id=analysis.id,
                    ),
                    pen_text,
                    f"Penalty in {doc.title}",
                )
                det_claims.append(SourcedStatement(text=pen_text, sources=[registry[sid]]))

    # 2. Clauses (prioritize red and yellow clauses for risks and verification).
    for clause in clauses[:40]:
        doc = doc_by_id.get(clause.document_id)
        doc_title = doc.title if doc else ""
        clause_summary = (clause.summary or clause.risk_reason or clause.text)[:300].strip()
        if not clause_summary:
            continue
        sid = register(
            BriefSource(
                source_kind="clause",
                document_id=clause.document_id,
                document_title=doc_title,
                page_no=clause.page_no,
                clause_no=clause.clause_no,
                ref_id=clause.id,
            ),
            clause.text[:400],
            f"{doc_title}, page {clause.page_no}, clause {clause.clause_no}",
        )
        if clause.risk_level in {"red", "yellow"}:
            reason_text = (clause.risk_reason or clause_summary).strip()
            risk_lvl: RiskLevel = "red" if clause.risk_level == "red" else "yellow"
            det_risks.append(
                RiskIssueItem(
                    risk_level=risk_lvl,
                    text=reason_text,
                    sources=[registry[sid]],
                )
            )
            det_verify.append(
                SourcedStatement(
                    text=f"Verify {doc_title} clause {clause.clause_no} (page {clause.page_no}).",
                    sources=[registry[sid]],
                )
            )
        elif len(det_key_facts) < 5:
            det_key_facts.append(SourcedStatement(text=clause_summary, sources=[registry[sid]]))

    # 3. Deadlines from case documents.
    if doc_ids:
        deadlines = list(
            db.scalars(
                select(Deadline)
                .where(Deadline.document_id.in_(doc_ids))
                .order_by(asc(Deadline.due_date))
            ).all()
        )
        for dl in deadlines:
            doc = doc_by_id.get(dl.document_id)
            doc_title = doc.title if doc else ""
            dl_text = f"{dl.title}: {dl.base_text}".strip(": ")
            sid = register(
                BriefSource(
                    source_kind="deadline",
                    document_id=dl.document_id,
                    document_title=doc_title,
                    ref_id=dl.id,
                ),
                dl_text,
                f"Deadline in {doc_title}",
            )
            det_chronology.append(
                ChronologyItem(
                    date=dl.due_date.isoformat() if dl.due_date else None,
                    text=dl.title,
                    sources=[registry[sid]],
                )
            )

    # 4. Hearings.
    for hearing in hearings:
        h_text = (
            f"Hearing ({hearing.stage or 'scheduled'}): "
            f"{hearing.outcome or hearing.notes or ''}"
        )
        sid = register(
            BriefSource(source_kind="hearing", ref_id=hearing.id),
            h_text,
            f"Hearing {hearing.hearing_date.isoformat()}",
        )
        det_chronology.append(
            ChronologyItem(
                date=hearing.hearing_date.isoformat(),
                text=h_text.strip(": "),
                sources=[registry[sid]],
            )
        )

    # 5. Open tasks, latest notes, evidence, authorities (always included with sources).
    task_items: list[BriefTaskItem] = []
    for task in tasks:
        task_items.append(
            BriefTaskItem(
                task_id=task.id,
                title=task.title,
                due_date=task.due_date.isoformat() if task.due_date else None,
                priority=task.priority,
                sources=[BriefSource(source_kind="task", ref_id=task.id)],
            )
        )

    note_items: list[BriefNoteItem] = []
    for note in notes:
        linked_clause = clause_by_id.get(note.clause_id) if note.clause_id else None
        linked_doc = doc_by_id.get(linked_clause.document_id) if linked_clause else None
        note_src = BriefSource(
            source_kind="note",
            document_id=linked_clause.document_id if linked_clause else None,
            document_title=linked_doc.title if linked_doc else None,
            page_no=linked_clause.page_no if linked_clause else None,
            clause_no=linked_clause.clause_no if linked_clause else None,
            ref_id=note.id,
        )
        register(note_src, note.body[:300], "Lawyer note")
        note_items.append(
            BriefNoteItem(
                note_id=note.id,
                body=note.body,
                clause_id=note.clause_id,
                created_at=note.created_at.isoformat() if note.created_at else "",
                sources=[note_src],
            )
        )

    evidence_items = [
        BriefEvidenceItem(
            evidence_id=ev.id,
            kind=ev.kind,
            title=ev.title,
            status=ev.status,
            sources=[BriefSource(source_kind="evidence", ref_id=ev.id)],
        )
        for ev in evidence_rows
    ]
    authority_items = [
        BriefAuthorityItem(
            authority_id=auth.id,
            law_name=chunk.law_name,
            section=chunk.section,
            source_url=chunk.source_url,
            note=auth.note,
            sources=[BriefSource(source_kind="authority", ref_id=auth.id)],
        )
        for auth, chunk in authority_rows
    ]

    if not det_snapshot:
        case_src = BriefSource(source_kind="case", ref_id=case.id)
        summary_line = (
            f"{case.title} ({case.court or 'court not recorded'}) — "
            f"stage: {case.stage or 'initial'}."
        )
        det_snapshot = [SourcedStatement(text=summary_line, sources=[case_src])]

    det_chronology.sort(key=lambda item: item.date or "9999-12-31")
    fallback_brief = CaseBriefData(
        header=_build_header(case, hearings),
        snapshot=det_snapshot[:5],
        key_facts=det_key_facts,
        chronology=det_chronology,
        claims_and_amounts=det_claims,
        risks_and_issues=det_risks,
        open_tasks=task_items,
        latest_notes=note_items,
        evidence=evidence_items,
        authorities=authority_items,
        verify_points=det_verify,
        disclaimer=BRIEF_DISCLAIMER_BY_LANG["en"],
    )
    return source_lines, registry, combined_map, fallback_brief


def generate_case_brief(
    db: Session,
    case: Case,
    user: User,
    llm_provider: LLMProvider,
    requested_lang: str | None = None,
) -> CaseBrief:
    """Compose a sourced case brief, polish wording via LLM, validate JSON, and persist version."""
    output_lang: OutputLanguage = normalize_output_language(requested_lang, fallback=user.language)
    disclaimer = BRIEF_DISCLAIMER_BY_LANG[output_lang]

    source_lines, registry, pii_map, fallback = _collect_case_context(db, case, user.id)
    brief_data = fallback.model_copy(update={"disclaimer": disclaimer})

    if source_lines and llm_provider.is_enabled:
        prompt = load_prompt("brief").format(
            output_language_name=_LANGUAGE_NAMES[output_lang],
            disclaimer_text=disclaimer,
            formatted_sources="\n".join(source_lines),
        )
        try:
            with llm_usage_context(feature="case_brief", user_id=user.id):
                llm_response = llm_provider.generate_text(
                    prompt,
                    expect_json=True,
                    temperature=0.1,
                )
            parsed = _BriefLLMOutput.model_validate(extract_json_payload(llm_response.text))

            def convert_statements(
                items: list[_RawStatement],
                limit: int = 20,
            ) -> list[SourcedStatement]:
                out: list[SourcedStatement] = []
                for item in items[:limit]:
                    sources = _resolve_sources(item.source_ids, registry)
                    text = restore_pii(item.text.strip(), pii_map)
                    if text and sources:
                        out.append(SourcedStatement(text=text, sources=sources))
                return out

            snapshot = convert_statements(parsed.snapshot, limit=5) or fallback.snapshot[:5]
            key_facts = convert_statements(parsed.key_facts) or fallback.key_facts
            claims = convert_statements(parsed.claims_and_amounts) or fallback.claims_and_amounts
            verify = convert_statements(parsed.verify_points) or fallback.verify_points

            chronology: list[ChronologyItem] = []
            for item in parsed.chronology[:30]:
                sources = _resolve_sources(item.source_ids, registry)
                text = restore_pii(item.text.strip(), pii_map)
                if text and sources:
                    chronology.append(
                        ChronologyItem(date=item.date, text=text, sources=sources)
                    )
            if not chronology:
                chronology = fallback.chronology

            risks: list[RiskIssueItem] = []
            for item in parsed.risks_and_issues[:20]:
                sources = _resolve_sources(item.source_ids, registry)
                text = restore_pii(item.text.strip(), pii_map)
                if text and sources:
                    risks.append(
                        RiskIssueItem(
                            risk_level=item.risk_level,
                            text=text,
                            sources=sources,
                        )
                    )
            if not risks:
                risks = fallback.risks_and_issues

            brief_data = CaseBriefData(
                header=fallback.header,
                snapshot=snapshot[:5],
                key_facts=key_facts,
                chronology=chronology,
                claims_and_amounts=claims,
                risks_and_issues=risks,
                open_tasks=fallback.open_tasks,
                latest_notes=fallback.latest_notes,
                evidence=fallback.evidence,
                authorities=fallback.authorities,
                verify_points=verify,
                disclaimer=disclaimer,
            )
        except (LLMError, ValueError, ValidationError):
            brief_data = fallback.model_copy(update={"disclaimer": disclaimer})

    max_version = db.scalar(
        select(func.max(CaseBrief.version)).where(CaseBrief.case_id == case.id)
    )
    next_version = int(max_version or 0) + 1
    row = CaseBrief(
        case_id=case.id,
        version=next_version,
        brief_json=brief_data.model_dump(mode="json"),
        generated_at=datetime.now(UTC),
        edited_by_user=False,
        is_stale=False,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row
