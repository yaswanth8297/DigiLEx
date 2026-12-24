import { useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { useState } from "react";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { Button, Card, PageHeader, Table, Toast } from "../components/ui/index.js";
import { adminRequest, downloadAdminCsv } from "./adminApi.js";

const LOG_CONFIGS = {
  audit: {
    title: "Audit log",
    subtitle: "Append-only record of every admin write action.",
    endpoint: "/admin/audit-logs",
    filename: "digilex-audit-logs.csv",
    columns: [
      { key: "created_at", header: "Time" },
      { key: "actor_role", header: "Actor role" },
      { key: "action", header: "Action" },
      { key: "target_type", header: "Target" },
      { key: "target_id", header: "Target ID" },
      { key: "ip", header: "IP" },
    ],
  },
  requests: {
    title: "Request log",
    subtitle: "Metadata-only HTTP request logs (zero bodies or headers).",
    endpoint: "/admin/logs/requests",
    filename: "digilex-request-logs.csv",
    columns: [
      { key: "created_at", header: "Time" },
      { key: "method", header: "Method" },
      { key: "path_template", header: "Route" },
      { key: "status", header: "Status" },
      { key: "latency_ms", header: "Latency (ms)" },
      { key: "user_id", header: "User ID" },
    ],
  },
  errors: {
    title: "Error log",
    subtitle: "4xx/5xx request failures and failed background job records.",
    endpoint: "/admin/logs/errors",
    filename: "digilex-error-logs.csv",
    columns: [
      { key: "created_at", header: "Time" },
      { key: "method", header: "Method" },
      { key: "path_template", header: "Route" },
      { key: "status", header: "Status" },
      { key: "latency_ms", header: "Latency (ms)" },
      { key: "request_id", header: "Request ID" },
    ],
  },
  llm: {
    title: "LLM call log",
    subtitle: "Provider, model, token counts, latency, and estimated cost (no prompts or outputs).",
    endpoint: "/admin/logs/llm",
    filename: "digilex-llm-logs.csv",
    columns: [
      { key: "created_at", header: "Time" },
      { key: "feature", header: "Feature" },
      { key: "provider", header: "Provider" },
      { key: "model", header: "Model" },
      { key: "tokens_in", header: "In" },
      { key: "tokens_out", header: "Out" },
      { key: "estimated_cost", header: "Cost ($)" },
      { key: "status", header: "Status" },
    ],
  },
  security: {
    title: "Security events",
    subtitle: "Failed logins, lockouts, admin sign-ins, and role changes.",
    endpoint: "/admin/security-events",
    filename: "digilex-security-events.csv",
    columns: [
      { key: "created_at", header: "Time" },
      { key: "kind", header: "Event" },
      { key: "user_id", header: "User ID" },
      { key: "ip", header: "IP" },
      { key: "user_agent", header: "User agent" },
    ],
  },
};

export default function AdminLogTablePage({ logKind = "audit" }) {
  const cfg = LOG_CONFIGS[logKind] || LOG_CONFIGS.audit;
  const [page, setPage] = useState(1);
  const [filterText, setFilterText] = useState("");
  const [exportErr, setExportErr] = useState("");

  const sp = new URLSearchParams({ page: String(page), page_size: "25" });
  if (filterText.trim()) {
    if (logKind === "audit") sp.set("action", filterText.trim());
    else if (logKind === "llm") sp.set("feature", filterText.trim());
    else if (logKind === "security") sp.set("kind", filterText.trim());
    else sp.set("path_template", filterText.trim());
  }

  const query = useQuery({
    queryKey: ["admin-logs", logKind, page, filterText],
    queryFn: () => adminRequest(`${cfg.endpoint}?${sp.toString()}`),
  });

  const rows = logKind === "errors" ? query.data?.request_errors || [] : query.data?.items || [];
  const failedJobs = logKind === "errors" ? query.data?.failed_jobs || [] : [];
  const jobColumns = [
    { key: "updated_at", header: "Updated" },
    { key: "document_id", header: "Document ID" },
    { key: "step", header: "Step" },
    { key: "status", header: "Status" },
    { key: "error", header: "Error" },
  ];

  const handleExport = async () => {
    setExportErr("");
    try {
      await downloadAdminCsv(`${cfg.endpoint}?${sp.toString()}`, cfg.filename);
    } catch (err) {
      setExportErr(err.message);
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        module="admin"
        title={cfg.title}
        subtitle={cfg.subtitle}
        actions={
          <Button module="admin" variant="secondary" onClick={handleExport}>
            <Download className="h-4 w-4" aria-hidden="true" />
            Export CSV
          </Button>
        }
      />

      {exportErr ? <Toast module="admin" tone="error" message={exportErr} onDismiss={() => setExportErr("")} /> : null}

      {logKind !== "errors" ? (
        <Card module="admin" className="p-4">
          <input
            value={filterText}
            onChange={(e) => {
              setFilterText(e.target.value);
              setPage(1);
            }}
            placeholder="Filter by action, feature, event kind, or route"
            className="ui-input max-w-md"
          />
        </Card>
      ) : null}

      {query.isLoading ? (
        <LoadingState />
      ) : query.isError ? (
        <ErrorState message={query.error.message} onRetry={() => query.refetch()} />
      ) : (
        <>
          <Table columns={cfg.columns} rows={rows} emptyMessage="No records found." />
          {logKind === "errors" ? (
            <div className="flex flex-col gap-2">
              <h2 className="text-base font-semibold text-admin-800">Failed background jobs</h2>
              <Table columns={jobColumns} rows={failedJobs} emptyMessage="No failed jobs." />
            </div>
          ) : null}
          <div className="flex items-center justify-between gap-2">
            <Button module="admin" variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
              Previous
            </Button>
            <span className="text-sm text-ink-2">Page {page}</span>
            <Button module="admin" variant="secondary" disabled={rows.length < 25} onClick={() => setPage((p) => p + 1)}>
              Next
            </Button>
          </div>
        </>
      )}
    </div>
  );
}
