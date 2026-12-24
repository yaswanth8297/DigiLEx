import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { Badge, Button, Card, FormField, PageHeader, Toast } from "../components/ui/index.js";
import { adminRequest } from "./adminApi.js";

export default function AdminSettingsPage() {
  const qc = useQueryClient();
  const flagsQuery = useQuery({
    queryKey: ["admin-flags"],
    queryFn: () => adminRequest("/admin/flags"),
  });
  const settingsQuery = useQuery({
    queryKey: ["admin-settings"],
    queryFn: () => adminRequest("/admin/settings"),
  });

  const [maintenance, setMaintenance] = useState(false);
  const [maintMessage, setMaintMessage] = useState("");
  const [retentionDays, setRetentionDays] = useState("90");
  const [toast, setToast] = useState("");

  useEffect(() => {
    const raw = settingsQuery.data;
    if (!Array.isArray(raw)) return;
    const maint = raw.find((item) => item.key === "maintenance_mode")?.value_json || {};
    const ret = raw.find((item) => item.key === "log_retention_days")?.value_json || {};
    setMaintenance(Boolean(maint.enabled));
    setMaintMessage(String(maint.message || ""));
    setRetentionDays(String(ret.days ?? 90));
  }, [settingsQuery.data]);

  const toggleFlagMut = useMutation({
    mutationFn: ({ key, enabled }) =>
      adminRequest(`/admin/flags/${key}`, { method: "PATCH", body: { enabled } }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-flags"] });
      setToast("Feature flag updated.");
    },
  });

  const saveSettingsMut = useMutation({
    mutationFn: () =>
      adminRequest("/admin/settings", {
        method: "PATCH",
        body: {
          maintenance_mode: { enabled: maintenance, message: maintMessage },
          log_retention_days: { days: Number(retentionDays) },
        },
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-settings"] });
      setToast("Site settings saved and audited.");
    },
  });

  if (flagsQuery.isLoading || settingsQuery.isLoading) return <LoadingState />;
  if (flagsQuery.isError) return <ErrorState message={flagsQuery.error.message} />;

  const flags = Array.isArray(flagsQuery.data)
    ? flagsQuery.data
    : flagsQuery.data?.items || [];

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        module="admin"
        title="Flags, maintenance & retention"
        subtitle="Toggle platform features and configure maintenance mode."
      />
      {toast ? <Toast module="admin" tone="success" message={toast} onDismiss={() => setToast("")} /> : null}
      {saveSettingsMut.isError ? <Toast module="admin" tone="error" message={saveSettingsMut.error.message} /> : null}
      {toggleFlagMut.isError ? <Toast module="admin" tone="error" message={toggleFlagMut.error.message} /> : null}

      <Card module="admin" className="p-5">
        <h2 className="mb-3 text-base font-semibold text-admin-800">Feature flags</h2>
        <div className="divide-y divide-line">
          {flags.map((f) => (
            <div key={f.key} className="flex items-center justify-between gap-3 py-3">
              <div>
                <p className="font-mono text-sm font-semibold text-ink">{f.key}</p>
                <p className="text-xs text-ink-3">{f.description}</p>
              </div>
              <Button
                module="admin"
                variant={f.enabled ? "primary" : "secondary"}
                onClick={() => toggleFlagMut.mutate({ key: f.key, enabled: !f.enabled })}
              >
                {f.enabled ? "Enabled" : "Disabled"}
              </Button>
            </div>
          ))}
        </div>
      </Card>

      <Card module="admin" className="flex max-w-2xl flex-col gap-4 p-5">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-base font-semibold text-admin-800">Maintenance & retention</h2>
          {maintenance ? <Badge module="admin" tone="warn">MAINTENANCE ON</Badge> : null}
        </div>
        <label className="flex min-h-[48px] items-center gap-3 text-sm text-ink">
          <input
            type="checkbox"
            checked={maintenance}
            onChange={(e) => setMaintenance(e.target.checked)}
            className="h-5 w-5 accent-admin-warn"
          />
          Enable maintenance mode (returns 503 on non-admin routes)
        </label>
        <FormField id="maint-msg" label="Maintenance message" module="admin">
          <input
            id="maint-msg"
            value={maintMessage}
            onChange={(e) => setMaintMessage(e.target.value)}
            className="ui-input"
          />
        </FormField>
        <FormField id="ret-days" label="Log retention days" module="admin">
          <input
            id="ret-days"
            type="number"
            value={retentionDays}
            onChange={(e) => setRetentionDays(e.target.value)}
            className="ui-input"
          />
        </FormField>
        <Button module="admin" disabled={saveSettingsMut.isPending} onClick={() => saveSettingsMut.mutate()} className="w-fit">
          Save settings
        </Button>
      </Card>
    </div>
  );
}
