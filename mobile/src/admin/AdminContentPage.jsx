import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import {
  Badge,
  Button,
  Card,
  FormField,
  Modal,
  PageHeader,
  Tabs,
  Toast,
} from "../components/ui/index.js";
import { adminRequest } from "./adminApi.js";

const CONTENT_TABS = [
  { key: "glossary", label: "Glossary" },
  { key: "rights", label: "Rights cards" },
  { key: "checklists", label: "Checklists" },
  { key: "aid", label: "Legal aid" },
  { key: "laws", label: "Laws" },
];

export default function AdminContentPage() {
  const qc = useQueryClient();
  const [kind, setKind] = useState("glossary");
  const [modalOpen, setModalOpen] = useState(false);
  const [enJson, setEnJson] = useState('{"term":"","definition":""}');
  const [teJson, setTeJson] = useState('{"term":"","definition":""}');
  const [reviewed, setReviewed] = useState(false);
  const [lawPayload, setLawPayload] = useState("");
  const [toast, setToast] = useState("");
  const [errMsg, setErrMsg] = useState("");

  const listQuery = useQuery({
    queryKey: ["admin-content", kind],
    queryFn: () =>
      kind === "laws"
        ? adminRequest("/admin/content/laws")
        : adminRequest(`/admin/content/${kind}`),
  });

  const createMutation = useMutation({
    mutationFn: () => {
      const enObj = JSON.parse(enJson);
      const teObj = JSON.parse(teJson);
      return Promise.all([
        adminRequest(`/admin/content/${kind}`, {
          method: "POST",
          body: { language: "en", data_json: { ...enObj, reviewed } },
        }),
        adminRequest(`/admin/content/${kind}`, {
          method: "POST",
          body: { language: "te", data_json: { ...teObj, reviewed } },
        }),
      ]);
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-content", kind] });
      setModalOpen(false);
      setToast("English and Telugu items created and audited.");
      setErrMsg("");
    },
    onError: (err) => setErrMsg(err.message),
  });

  const deleteMutation = useMutation({
    mutationFn: (id) =>
      adminRequest(`/admin/content/${kind}/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-content", kind] });
      setToast("Item deleted.");
    },
  });

  const ingestMutation = useMutation({
    mutationFn: () =>
      adminRequest("/admin/content/laws/ingest", {
        method: "POST",
        body: JSON.parse(lawPayload),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-content", "laws"] });
      setLawPayload("");
      setToast("Law JSON ingested cleanly.");
      setErrMsg("");
    },
    onError: (err) => setErrMsg(err.message),
  });

  const items = Array.isArray(listQuery.data)
    ? listQuery.data
    : listQuery.data?.items || [];

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        module="admin"
        title="Content editor"
        subtitle="Manage bilingual curated content and law corpus ingestion."
        actions={
          kind !== "laws" ? (
            <Button module="admin" onClick={() => setModalOpen(true)}>
              Add EN + TE item
            </Button>
          ) : null
        }
      />

      {toast ? <Toast module="admin" tone="success" message={toast} onDismiss={() => setToast("")} /> : null}
      {errMsg ? <Toast module="admin" tone="error" message={errMsg} onDismiss={() => setErrMsg("")} /> : null}

      <Tabs module="admin" tabs={CONTENT_TABS} activeKey={kind} onChange={setKind} />

      {kind === "laws" ? (
        <Card module="admin" className="flex flex-col gap-3 p-5">
          <FormField id="law-ingest" label="Ingest law JSON" module="admin">
            <textarea
              id="law-ingest"
              rows={5}
              value={lawPayload}
              onChange={(e) => setLawPayload(e.target.value)}
              placeholder='{"law_name":"...","source_url":"https://...","sections":[{"section":"1","text":"..."}]}'
              className="ui-input min-h-[120px] py-2 font-mono text-xs"
            />
          </FormField>
          <Button
            module="admin"
            disabled={!lawPayload.trim() || ingestMutation.isPending}
            onClick={() => ingestMutation.mutate()}
            className="w-fit"
          >
            Ingest law file
          </Button>
        </Card>
      ) : null}

      {listQuery.isLoading ? (
        <LoadingState />
      ) : listQuery.isError ? (
        <ErrorState message={listQuery.error.message} />
      ) : (
        <div className="flex flex-col gap-3">
          {items.map((item, idx) => (
            <Card key={item.id || idx} module="admin" className="flex items-start justify-between gap-3 p-4">
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <Badge module="admin">{item.language || "law"}</Badge>
                  {item.data_json?.reviewed ? <Badge module="admin" tone="highlight">Reviewed</Badge> : null}
                </div>
                <pre className="mt-2 overflow-x-auto text-xs text-ink-2">
                  {JSON.stringify(item.data_json || item, null, 2)}
                </pre>
              </div>
              {kind !== "laws" && item.id ? (
                <Button module="admin" variant="destructive" onClick={() => deleteMutation.mutate(item.id)}>
                  Delete
                </Button>
              ) : null}
            </Card>
          ))}
        </div>
      )}

      <Modal
        open={modalOpen}
        module="admin"
        title={`Create bilingual ${kind} entry`}
        onClose={() => setModalOpen(false)}
        footer={
          <>
            <Button module="admin" variant="secondary" onClick={() => setModalOpen(false)}>Cancel</Button>
            <Button module="admin" disabled={createMutation.isPending} onClick={() => createMutation.mutate()}>
              Save EN + TE
            </Button>
          </>
        }
      >
        <div className="grid gap-3 sm:grid-cols-2">
          <FormField id="en-json" label="English JSON" module="admin">
            <textarea
              id="en-json"
              rows={6}
              value={enJson}
              onChange={(e) => setEnJson(e.target.value)}
              className="ui-input min-h-[140px] py-2 font-mono text-xs"
            />
          </FormField>
          <FormField id="te-json" label="Telugu JSON" module="admin">
            <textarea
              id="te-json"
              rows={6}
              value={teJson}
              onChange={(e) => setTeJson(e.target.value)}
              className="ui-input min-h-[140px] py-2 font-mono text-xs"
            />
          </FormField>
        </div>
        <label className="mt-3 flex min-h-[48px] items-center gap-2 text-sm text-ink">
          <input
            type="checkbox"
            checked={reviewed}
            onChange={(e) => setReviewed(e.target.checked)}
            className="h-5 w-5 accent-admin-800"
          />
          Mark as human-reviewed
        </label>
      </Modal>
    </div>
  );
}
