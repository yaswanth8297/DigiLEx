import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { Button, Card, FormField, PageHeader, Toast } from "../components/ui/index.js";
import { adminRequest } from "./adminApi.js";

export default function AdminAiPage() {
  const qc = useQueryClient();
  const query = useQuery({
    queryKey: ["admin-ai-settings"],
    queryFn: () => adminRequest("/admin/ai/settings"),
  });

  const [provider, setProvider] = useState("");
  const [model, setModel] = useState("");
  const [rpm, setRpm] = useState("10");
  const [testResult, setTestResult] = useState("");
  const [toast, setToast] = useState("");

  useEffect(() => {
    if (query.data) {
      setProvider(query.data.provider || "");
      setModel(query.data.model || "");
      setRpm(String(query.data.rpm_limit ?? 10));
    }
  }, [query.data]);

  const saveMut = useMutation({
    mutationFn: () =>
      adminRequest("/admin/ai/settings", {
        method: "PATCH",
        body: { provider, model, rpm_limit: Number(rpm) },
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-ai-settings"] });
      setToast("AI settings updated and audited.");
    },
  });

  const testMut = useMutation({
    mutationFn: () => adminRequest("/admin/ai/test", { method: "POST" }),
    onSuccess: (res) => setTestResult(JSON.stringify(res, null, 2)),
  });

  if (query.isLoading) return <LoadingState />;
  if (query.isError) return <ErrorState message={query.error.message} />;

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        module="admin"
        title="AI controls"
        subtitle="Configure provider, model, rate limits, and run a fixed sample prompt check."
      />
      {toast ? <Toast module="admin" tone="success" message={toast} onDismiss={() => setToast("")} /> : null}
      {saveMut.isError ? <Toast module="admin" tone="error" message={saveMut.error.message} /> : null}
      {testMut.isError ? <Toast module="admin" tone="error" message={testMut.error.message} /> : null}
      <Card module="admin" className="grid max-w-2xl gap-4 p-5">
        <FormField id="ai-prov" label="Provider" module="admin">
          <input id="ai-prov" value={provider} onChange={(e) => setProvider(e.target.value)} className="ui-input" />
        </FormField>
        <FormField id="ai-model" label="Model" module="admin">
          <input id="ai-model" value={model} onChange={(e) => setModel(e.target.value)} className="ui-input" />
        </FormField>
        <FormField id="ai-rpm" label="AI requests per minute" module="admin">
          <input id="ai-rpm" type="number" value={rpm} onChange={(e) => setRpm(e.target.value)} className="ui-input" />
        </FormField>
        <div className="flex flex-wrap gap-3">
          <Button module="admin" disabled={saveMut.isPending} onClick={() => saveMut.mutate()}>
            Save AI settings
          </Button>
          <Button module="admin" variant="secondary" disabled={testMut.isPending} onClick={() => testMut.mutate()}>
            Test with fixed prompt
          </Button>
        </div>
        {testResult ? (
          <pre className="overflow-x-auto rounded-control border border-line bg-sunken p-3 text-xs text-ink">
            {testResult}
          </pre>
        ) : null}
      </Card>
    </div>
  );
}
