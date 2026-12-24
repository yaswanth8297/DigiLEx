import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Briefcase, CloudOff, Plus, Search } from "lucide-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { createLawyerCase, listLawyerCases } from "../api/lawyer.js";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  FormField,
  Modal,
  PageHeader,
  Table,
} from "../components/ui/index.js";
import { listOfflineLawyerCaseIds } from "../features/offlineDb.js";

function splitTags(str) {
  return str
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

export default function LawyerCasesPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const qc = useQueryClient();

  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [stage, setStage] = useState("");
  const [tag, setTag] = useState("");
  const [openCreate, setOpenCreate] = useState(false);
  const [offlineIds, setOfflineIds] = useState([]);

  const [form, setForm] = useState({
    title: "",
    case_number: "",
    court: "",
    case_type: "",
    stage: "",
    client_name: "",
    opposite_party: "",
    tags: "",
  });

  useEffect(() => {
    listOfflineLawyerCaseIds().then(setOfflineIds);
  }, []);

  const casesQuery = useQuery({
    queryKey: ["lawyer-cases", { q, status, stage, tag }],
    queryFn: () => listLawyerCases({ q, status, stage, tag, page: 1, page_size: 50 }),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      createLawyerCase({
        title: form.title.trim(),
        case_number: form.case_number.trim() || null,
        court: form.court.trim() || null,
        case_type: form.case_type.trim() || null,
        stage: form.stage.trim() || null,
        client_name: form.client_name.trim() || null,
        opposite_party: form.opposite_party.trim() || null,
        tags: splitTags(form.tags),
      }),
    onSuccess: (created) => {
      qc.invalidateQueries({ queryKey: ["lawyer-cases"] });
      qc.invalidateQueries({ queryKey: ["lawyer-dashboard"] });
      setOpenCreate(false);
      setForm({
        title: "",
        case_number: "",
        court: "",
        case_type: "",
        stage: "",
        client_name: "",
        opposite_party: "",
        tags: "",
      });
      navigate(`/lawyer/cases/${created.id}`);
    },
  });

  const items = casesQuery.data?.items ?? [];

  const columns = [
    {
      key: "title",
      header: t("lawyer.cases.titleLabel"),
      render: (row) => (
        <div className="flex flex-col">
          <Link
            to={`/lawyer/cases/${row.id}`}
            className="focus-lawyer font-medium text-lawyer-900 hover:underline"
          >
            {row.title}
          </Link>
          <span className="text-xs text-ink-3">
            {[row.case_number, row.client_name].filter(Boolean).join(" · ")}
          </span>
        </div>
      ),
    },
    { key: "court", header: t("lawyer.cases.courtLabel") },
    { key: "stage", header: t("lawyer.cases.stageLabel") },
    {
      key: "status",
      header: t("lawyer.cases.statusAll"),
      render: (row) => (
        <div className="flex flex-wrap items-center gap-1.5">
          <Badge module="lawyer">{row.status}</Badge>
          {offlineIds.includes(row.id) ? (
            <Badge module="lawyer" tone="neutral">
              <CloudOff className="h-3 w-3" aria-hidden="true" />
              {t("lawyer.offline.savedBadge")}
            </Badge>
          ) : null}
        </div>
      ),
    },
    {
      key: "next_hearing_date",
      header: t("lawyer.cases.nextHearing"),
      render: (row) => <span className="tabular-nums">{row.next_hearing_date || "—"}</span>,
    },
  ];

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        module="lawyer"
        serif
        title={t("lawyer.cases.title")}
        subtitle={t("lawyer.cases.subtitle")}
        actions={
          <Button module="lawyer" onClick={() => setOpenCreate(true)}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            {t("lawyer.cases.newCaseButton")}
          </Button>
        }
      />

      {/* Search & Filters */}
      <Card module="lawyer" className="grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="relative sm:col-span-2 lg:col-span-1">
          <Search className="pointer-events-none absolute left-3.5 top-3.5 h-5 w-5 text-ink-3" aria-hidden="true" />
          <input
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder={t("lawyer.cases.searchPlaceholder")}
            aria-label={t("lawyer.cases.searchPlaceholder")}
            className="ui-input pl-11"
          />
        </div>
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          aria-label={t("lawyer.cases.statusAll")}
          className="ui-input"
        >
          <option value="">{t("lawyer.cases.statusAll")}</option>
          <option value="open">{t("lawyer.cases.statusOpen")}</option>
          <option value="closed">{t("lawyer.cases.statusClosed")}</option>
          <option value="archived">{t("lawyer.cases.statusArchived")}</option>
        </select>
        <input
          value={stage}
          onChange={(e) => setStage(e.target.value)}
          placeholder={t("lawyer.cases.stagePlaceholder")}
          aria-label={t("lawyer.cases.stagePlaceholder")}
          className="ui-input"
        />
        <input
          value={tag}
          onChange={(e) => setTag(e.target.value)}
          placeholder={t("lawyer.cases.tagPlaceholder")}
          aria-label={t("lawyer.cases.tagPlaceholder")}
          className="ui-input"
        />
      </Card>

      {casesQuery.isLoading ? (
        <LoadingState />
      ) : casesQuery.isError ? (
        <ErrorState message={t("errors.UNKNOWN")} onRetry={() => casesQuery.refetch()} />
      ) : items.length === 0 ? (
        <EmptyState
          module="lawyer"
          icon={Briefcase}
          title={t("lawyer.cases.emptyTitle")}
          description={t("lawyer.cases.emptyBody")}
          action={
            <Button module="lawyer" onClick={() => setOpenCreate(true)}>
              {t("lawyer.cases.newCaseButton")}
            </Button>
          }
        />
      ) : (
        <>
          {/* Desktop Table */}
          <div className="hidden lg:block">
            <Table columns={columns} rows={items} emptyMessage={t("lawyer.cases.emptyTitle")} />
          </div>

          {/* Phone / Tablet Cards */}
          <div className="grid gap-3 sm:grid-cols-2 lg:hidden">
            {items.map((row) => (
              <Link key={row.id} to={`/lawyer/cases/${row.id}`}>
                <Card module="lawyer" className="flex h-full flex-col justify-between p-4 hover:border-lawyer-700">
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <h2 className="text-base font-semibold text-lawyer-900">{row.title}</h2>
                      <Badge module="lawyer">{row.status}</Badge>
                    </div>
                    <p className="mt-1 text-xs text-ink-3">
                      {[row.case_number, row.court].filter(Boolean).join(" · ")}
                    </p>
                  </div>
                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-ink-2">
                    <span>{t("lawyer.cases.docsCount", { count: row.document_count ?? 0 })}</span>
                    <span className="tabular-nums">{row.next_hearing_date || "—"}</span>
                  </div>
                </Card>
              </Link>
            ))}
          </div>
        </>
      )}

      <Modal
        open={openCreate}
        module="lawyer"
        title={t("lawyer.cases.createTitle")}
        onClose={() => setOpenCreate(false)}
        footer={
          <>
            <Button module="lawyer" variant="secondary" onClick={() => setOpenCreate(false)}>
              {t("lawyer.brief.cancelEdit")}
            </Button>
            <Button
              module="lawyer"
              disabled={!form.title.trim() || createMutation.isPending}
              onClick={() => createMutation.mutate()}
            >
              {t("lawyer.cases.createSubmit")}
            </Button>
          </>
        }
      >
        <div className="flex flex-col gap-3">
          {createMutation.isError ? <ErrorState message={t("errors.UNKNOWN")} /> : null}
          <FormField id="c-title" label={t("lawyer.cases.titleLabel")} module="lawyer" required>
            <input
              id="c-title"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              className="ui-input"
            />
          </FormField>
          <div className="grid gap-3 sm:grid-cols-2">
            <FormField id="c-num" label={t("lawyer.cases.caseNumberLabel")} module="lawyer">
              <input
                id="c-num"
                value={form.case_number}
                onChange={(e) => setForm({ ...form, case_number: e.target.value })}
                className="ui-input"
              />
            </FormField>
            <FormField id="c-court" label={t("lawyer.cases.courtLabel")} module="lawyer">
              <input
                id="c-court"
                value={form.court}
                onChange={(e) => setForm({ ...form, court: e.target.value })}
                className="ui-input"
              />
            </FormField>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <FormField id="c-client" label={t("lawyer.cases.clientLabel")} module="lawyer">
              <input
                id="c-client"
                value={form.client_name}
                onChange={(e) => setForm({ ...form, client_name: e.target.value })}
                className="ui-input"
              />
            </FormField>
            <FormField id="c-opp" label={t("lawyer.cases.oppositePartyLabel")} module="lawyer">
              <input
                id="c-opp"
                value={form.opposite_party}
                onChange={(e) => setForm({ ...form, opposite_party: e.target.value })}
                className="ui-input"
              />
            </FormField>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <FormField id="c-type" label={t("lawyer.cases.caseTypeLabel")} module="lawyer">
              <input
                id="c-type"
                value={form.case_type}
                onChange={(e) => setForm({ ...form, case_type: e.target.value })}
                className="ui-input"
              />
            </FormField>
            <FormField id="c-stage" label={t("lawyer.cases.stageLabel")} module="lawyer">
              <input
                id="c-stage"
                value={form.stage}
                onChange={(e) => setForm({ ...form, stage: e.target.value })}
                className="ui-input"
              />
            </FormField>
          </div>
          <FormField id="c-tags" label={t("lawyer.cases.tagsLabel")} module="lawyer">
            <input
              id="c-tags"
              value={form.tags}
              onChange={(e) => setForm({ ...form, tags: e.target.value })}
              className="ui-input"
            />
          </FormField>
        </div>
      </Modal>
    </div>
  );
}
