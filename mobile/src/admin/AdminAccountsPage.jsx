import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { Badge, Button, Card, FormField, PageHeader, Toast } from "../components/ui/index.js";
import { adminRequest } from "./adminApi.js";

export default function AdminAccountsPage() {
  const qc = useQueryClient();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [toast, setToast] = useState("");

  const query = useQuery({
    queryKey: ["admin-accounts"],
    queryFn: () => adminRequest("/admin/admins"),
  });

  const createMut = useMutation({
    mutationFn: () =>
      adminRequest("/admin/admins", {
        method: "POST",
        body: { email: email.trim(), initial_password: password },
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-accounts"] });
      setEmail("");
      setPassword("");
      setToast("Admin account created and audited.");
    },
  });

  const disableMut = useMutation({
    mutationFn: (id) =>
      adminRequest(`/admin/admins/${id}/disable`, {
        method: "POST",
        body: { reason: "Disabled by admin" },
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-accounts"] });
      setToast("Admin account disabled.");
    },
  });

  const resetTotpMut = useMutation({
    mutationFn: (id) => adminRequest(`/admin/admins/${id}/reset-totp`, { method: "POST" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-accounts"] });
      setToast("2FA reset — admin must reconfigure TOTP on next login.");
    },
  });

  const items = Array.isArray(query.data) ? query.data : query.data?.items || [];

  return (
    <div className="flex flex-col gap-5">
      <PageHeader module="admin" title="Admin accounts" subtitle="Create, disable, or reset 2FA for admins." />
      {toast ? <Toast module="admin" tone="success" message={toast} onDismiss={() => setToast("")} /> : null}
      {createMut.isError ? <Toast module="admin" tone="error" message={createMut.error.message} /> : null}
      {disableMut.isError ? <Toast module="admin" tone="error" message={disableMut.error.message} /> : null}
      {resetTotpMut.isError ? <Toast module="admin" tone="error" message={resetTotpMut.error.message} /> : null}

      <Card module="admin" className="grid gap-3 p-5 md:grid-cols-3">
        <FormField id="new-admin-email" label="Email" module="admin" required>
          <input id="new-admin-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="ui-input" />
        </FormField>
        <FormField id="new-admin-pwd" label="Initial password (12+)" module="admin" required>
          <input id="new-admin-pwd" type="password" value={password} onChange={(e) => setPassword(e.target.value)} className="ui-input" />
        </FormField>
        <div className="flex items-end">
          <Button
            module="admin"
            disabled={!email.trim() || password.length < 12 || createMut.isPending}
            onClick={() => createMut.mutate()}
          >
            Create admin
          </Button>
        </div>
      </Card>

      {query.isLoading ? (
        <LoadingState />
      ) : query.isError ? (
        <ErrorState message={query.error.message} />
      ) : (
        items.map((a) => (
          <Card key={a.id} module="admin" className="flex flex-wrap items-center justify-between gap-3 p-4">
            <div>
              <p className="font-medium text-ink">{a.email}</p>
              <div className="mt-1 flex gap-2">
                <Badge module="admin">{a.status}</Badge>
                <Badge module="admin" tone="neutral">{a.totp_enabled ? "2FA on" : "2FA pending"}</Badge>
              </div>
            </div>
            <div className="flex gap-2">
              <Button module="admin" variant="secondary" onClick={() => resetTotpMut.mutate(a.id)}>
                Reset 2FA
              </Button>
              <Button module="admin" variant="destructive" onClick={() => disableMut.mutate(a.id)}>
                Disable
              </Button>
            </div>
          </Card>
        ))
      )}
    </div>
  );
}
