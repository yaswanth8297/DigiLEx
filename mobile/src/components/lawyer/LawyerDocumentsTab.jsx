import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeftRight, FileText, Upload } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "../../api/client.js";
import {
  compareCaseDocuments,
  fetchLawyerDocumentClauses,
  uploadCaseDocument,
} from "../../api/lawyer.js";
import ErrorState from "../ErrorState.jsx";
import LoadingState from "../LoadingState.jsx";
import { Badge, Button, Card, EmptyState, Modal, RiskBadge } from "../ui/index.js";

export default function LawyerDocumentsTab({
  caseId,
  documents = [],
  language,
  isOffline = false,
  initialDocId = null,
}) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [selectedDocId, setSelectedDocId] = useState(initialDocId);
  const [clauseMode, setClauseMode] = useState("professional");
  const [docA, setDocA] = useState("");
  const [docB, setDocB] = useState("");
  const [compareResult, setCompareResult] = useState(null);

  const uploadMutation = useMutation({
    mutationFn: (file) => uploadCaseDocument(caseId, file, { language }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["lawyer-case-docs", caseId] });
      qc.invalidateQueries({ queryKey: ["lawyer-brief", caseId] });
    },
  });

  const clausesQuery = useQuery({
    queryKey: ["lawyer-doc-clauses", selectedDocId, clauseMode],
    queryFn: () => fetchLawyerDocumentClauses(selectedDocId, clauseMode),
    enabled: Boolean(selectedDocId) && !isOffline,
  });

  const compareMutation = useMutation({
    mutationFn: () =>
      compareCaseDocuments(caseId, {
        document_a_id: docA,
        document_b_id: docB,
        lang: language,
      }),
    onSuccess: (res) => setCompareResult(res),
  });

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <label className="focus-lawyer inline-flex min-h-[48px] cursor-pointer items-center gap-2 rounded-control bg-lawyer-700 px-5 text-sm font-medium text-white hover:bg-lawyer-800">
          <Upload className="h-4 w-4" aria-hidden="true" />
          <span>{uploadMutation.isPending ? t("lawyer.docs.uploading") : t("lawyer.docs.uploadButton")}</span>
          <input
            type="file"
            accept=".pdf,.docx,.jpg,.jpeg,.png"
            disabled={isOffline || uploadMutation.isPending}
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) uploadMutation.mutate(file);
              e.target.value = "";
            }}
          />
        </label>
      </div>

      {uploadMutation.isError ? (
        <ErrorState
          message={t(
            uploadMutation.error instanceof ApiError
              ? uploadMutation.error.i18nKey
              : "errors.UNKNOWN"
          )}
          code={uploadMutation.error instanceof ApiError ? uploadMutation.error.code : null}
        />
      ) : null}

      {documents.length === 0 ? (
        <EmptyState
          module="lawyer"
          icon={FileText}
          title={t("lawyer.docs.emptyTitle")}
          description={t("lawyer.docs.emptyBody")}
        />
      ) : (
        <div className="grid gap-3 sm:grid-cols-2">
          {documents.map((doc) => (
            <Card key={doc.id} module="lawyer" className="flex flex-col justify-between p-4">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <h3 className="text-base font-semibold text-ink">{doc.title}</h3>
                  <Badge module="lawyer">{doc.status}</Badge>
                </div>
                <p className="mt-1 text-xs text-ink-3">{doc.doc_type || doc.language}</p>
              </div>
              <div className="mt-4">
                <Button
                  module="lawyer"
                  variant="secondary"
                  disabled={isOffline}
                  onClick={() => {
                    setClauseMode("professional");
                    setSelectedDocId(doc.id);
                  }}
                >
                  {t("lawyer.docs.reviewClauses")}
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Compare two documents inside this case */}
      <Card module="lawyer" className="p-5">
        <div className="flex items-center gap-2">
          <ArrowLeftRight className="h-5 w-5 text-lawyer-700" aria-hidden="true" />
          <h3 className="text-base font-semibold text-lawyer-900">{t("lawyer.docs.compareTitle")}</h3>
        </div>
        {documents.length < 2 ? (
          <p className="mt-2 text-sm text-ink-3">{t("lawyer.docs.needTwoDocs")}</p>
        ) : (
          <div className="mt-3 flex flex-col gap-3">
            <div className="grid gap-3 sm:grid-cols-2">
              <select
                value={docA}
                onChange={(e) => setDocA(e.target.value)}
                aria-label={t("lawyer.docs.docA")}
                className="ui-input"
              >
                <option value="">{t("lawyer.docs.docA")}</option>
                {documents.map((d) => (
                  <option key={d.id} value={d.id}>{d.title}</option>
                ))}
              </select>
              <select
                value={docB}
                onChange={(e) => setDocB(e.target.value)}
                aria-label={t("lawyer.docs.docB")}
                className="ui-input"
              >
                <option value="">{t("lawyer.docs.docB")}</option>
                {documents.map((d) => (
                  <option key={d.id} value={d.id}>{d.title}</option>
                ))}
              </select>
            </div>
            <Button
              module="lawyer"
              disabled={!docA || !docB || docA === docB || isOffline || compareMutation.isPending}
              onClick={() => compareMutation.mutate()}
              className="w-fit"
            >
              {t("lawyer.docs.compareButton")}
            </Button>
            {compareResult ? (
              <div className="mt-2 flex flex-col gap-2 border-t border-line pt-3">
                <div className="flex flex-wrap gap-2">
                  <Badge module="lawyer">+{compareResult.added_count}</Badge>
                  <Badge module="lawyer" tone="neutral">-{compareResult.removed_count}</Badge>
                  <Badge module="lawyer" tone="highlight">~{compareResult.changed_count}</Badge>
                </div>
                {(compareResult.changes || []).map((chg, idx) => (
                  <div key={idx} className="rounded-control border border-line bg-page p-3 text-sm">
                    <span className="mr-2 font-semibold uppercase text-lawyer-900">
                      {chg.change_type}
                    </span>
                    <span>{chg.summary}</span>
                  </div>
                ))}
              </div>
            ) : null}
          </div>
        )}
      </Card>

      {/* Clause Review Modal with Professional / Client wording toggle */}
      <Modal
        open={Boolean(selectedDocId)}
        module="lawyer"
        title={clausesQuery.data?.document_title || t("lawyer.docs.reviewClauses")}
        onClose={() => setSelectedDocId(null)}
      >
        <div className="mb-4 flex flex-wrap gap-2">
          <Button
            module="lawyer"
            variant={clauseMode === "professional" ? "primary" : "secondary"}
            onClick={() => setClauseMode("professional")}
          >
            {t("lawyer.docs.professionalMode")}
          </Button>
          <Button
            module="lawyer"
            variant={clauseMode === "plain" ? "primary" : "secondary"}
            onClick={() => setClauseMode("plain")}
          >
            {t("lawyer.docs.plainMode")}
          </Button>
        </div>

        {clausesQuery.isLoading ? (
          <LoadingState />
        ) : clausesQuery.isError ? (
          <ErrorState message={t("errors.UNKNOWN")} />
        ) : (
          <div className="flex flex-col gap-3">
            {(clausesQuery.data?.clauses || []).map((clause) => (
              <div key={clause.id} className="rounded-control border border-line bg-page p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-lawyer-900">
                    p.{clause.page_no} · cl.{clause.clause_no}
                  </span>
                  {clause.risk_level ? <RiskBadge level={clause.risk_level} /> : null}
                </div>
                <p className="mt-2 text-sm text-ink">{clause.wording || clause.text}</p>
                {clauseMode === "professional" && (clause.section_references || []).length > 0 ? (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {clause.section_references.map((ref) => (
                      <Badge key={ref} module="lawyer">
                        {ref}
                      </Badge>
                    ))}
                  </div>
                ) : null}
              </div>
            ))}
          </div>
        )}
      </Modal>
    </div>
  );
}
