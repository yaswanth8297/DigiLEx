import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import {
  Badge,
  Button,
  Card,
  Drawer,
  FormField,
  Modal,
  PageHeader,
  Table,
  Toast,
} from "../components/ui/index.js";
import { adminRequest } from "./adminApi.js";

export default function AdminUsersPage() {
  const qc = useQueryClient();
  const [q, setQ] = useState("");
  const [role, setRole] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [selectedId, setSelectedId] = useState(null);
  const [confirmAction, setConfirmAction] = useState(null); // { type, user, newRole? }
  const [reason, setReason] = useState("");
  const [toast, setToast] = useState("");

  const sp = new URLSearchParams({ page: String(page), page_size: "20" });
  if (q.trim()) sp.set("q", q.trim());
  if (role) sp.set("role", role);
  if (status) sp.set("status", status);

  const usersQuery = useQuery({
    queryKey: ["admin-users", q, role, status, page],
    queryFn: () => adminRequest(`/admin/users?${sp.toString()}`),
  });

  const detailQuery = useQuery({
    queryKey: ["admin-user-detail", selectedId],
    queryFn: () => adminRequest(`/admin/users/${selectedId}`),
    enabled: Boolean(selectedId),
  });

  const actionMutation = useMutation({
    mutationFn: async ({ type, user, newRole, actionReason }) => {
      const safeReason = (actionReason || "").trim();
      if (type === "suspend") {
        return adminRequest(`/admin/users/${user.id}/suspend`, {
          method: "POST",
          body: { reason: safeReason },
        });
      }
      if (type === "reactivate") {
        return adminRequest(`/admin/users/${user.id}/reactivate`, {
          method: "POST",
          body: { reason: safeReason },
        });
      }
      if (type === "force_reset") {
        return adminRequest(`/admin/users/${user.id}/force-password-reset`, {
          method: "POST",
          body: { reason: safeReason },
        });
      }
      if (type === "role") {
        return adminRequest(`/admin/users/${user.id}/role`, {
          method: "PATCH",
          body: { role: newRole, reason: safeReason },
        });
      }
      if (type === "delete") {
        return adminRequest(`/admin/users/${user.id}`, {
          method: "DELETE",
        });
      }
      return null;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-users"] });
      qc.invalidateQueries({ queryKey: ["admin-user-detail"] });
      qc.invalidateQueries({ queryKey: ["admin-metrics"] });
      setConfirmAction(null);
      setReason("");
      setToast("User action applied and audited.");
    },
  });

  const rows = usersQuery.data?.items || [];
  const total = usersQuery.data?.total || 0;

  const columns = [
    { key: "email", header: "Email" },
    { key: "role", header: "Role", render: (r) => <Badge module="admin">{r.role}</Badge> },
    {
      key: "status",
      header: "Status",
      render: (r) => (
        <Badge module="admin" tone={r.status === "suspended" ? "warn" : "neutral"}>
          {r.status}
        </Badge>
      ),
    },
    { key: "last_login_at", header: "Last login", render: (r) => r.last_login_at || "—" },
    {
      key: "actions",
      header: "Details",
      render: (r) => (
        <Button module="admin" variant="secondary" onClick={() => setSelectedId(r.id)}>
          Inspect
        </Button>
      ),
    },
  ];

  const isDangerous = confirmAction?.type === "delete" || confirmAction?.type === "role";

  return (
    <div className="flex flex-col gap-5">
      <PageHeader module="admin" title="Users" subtitle={`Total matching: ${total}`} />

      {toast ? <Toast module="admin" tone="success" message={toast} onDismiss={() => setToast("")} /> : null}

      <Card module="admin" className="grid gap-3 p-4 md:grid-cols-3">
        <input
          value={q}
          onChange={(e) => {
            setQ(e.target.value);
            setPage(1);
          }}
          placeholder="Search email"
          aria-label="Search email"
          className="ui-input"
        />
        <select value={role} onChange={(e) => { setRole(e.target.value); setPage(1); }} className="ui-input">
          <option value="">All roles</option>
          <option value="citizen">citizen</option>
          <option value="lawyer">lawyer</option>
          <option value="admin">admin</option>
        </select>
        <select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} className="ui-input">
          <option value="">All statuses</option>
          <option value="active">active</option>
          <option value="suspended">suspended</option>
        </select>
      </Card>

      {usersQuery.isLoading ? (
        <LoadingState />
      ) : usersQuery.isError ? (
        <ErrorState message={usersQuery.error.message} onRetry={() => usersQuery.refetch()} />
      ) : (
        <>
          <Table columns={columns} rows={rows} emptyMessage="No users found." />
          <div className="flex items-center justify-between gap-2">
            <Button module="admin" variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
              Previous
            </Button>
            <span className="text-sm text-ink-2">Page {page}</span>
            <Button
              module="admin"
              variant="secondary"
              disabled={rows.length < 20}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </Button>
          </div>
        </>
      )}

      <Drawer
        open={Boolean(selectedId)}
        module="admin"
        title="User detail (metadata only)"
        onClose={() => setSelectedId(null)}
      >
        {detailQuery.isLoading ? (
          <LoadingState />
        ) : detailQuery.isError ? (
          <ErrorState message={detailQuery.error.message} />
        ) : detailQuery.data ? (
          <div className="flex flex-col gap-4">
            <div className="rounded-control border border-line bg-sunken/50 p-4 text-sm">
              <p><strong>Email:</strong> {detailQuery.data.email}</p>
              <p><strong>Role:</strong> {detailQuery.data.role}</p>
              <p><strong>Status:</strong> {detailQuery.data.status}</p>
              <p><strong>Documents:</strong> {detailQuery.data.document_count ?? 0}</p>
              <p><strong>Chats:</strong> {detailQuery.data.chat_count ?? 0}</p>
              <p><strong>Last login:</strong> {detailQuery.data.last_login_at || "—"}</p>
            </div>
            <div className="flex flex-col gap-2">
              {detailQuery.data.status === "active" ? (
                <Button
                  module="admin"
                  variant="warn"
                  onClick={() => setConfirmAction({ type: "suspend", user: detailQuery.data })}
                >
                  Suspend user
                </Button>
              ) : (
                <Button
                  module="admin"
                  onClick={() => setConfirmAction({ type: "reactivate", user: detailQuery.data })}
                >
                  Reactivate user
                </Button>
              )}
              <Button
                module="admin"
                variant="secondary"
                onClick={() => setConfirmAction({ type: "force_reset", user: detailQuery.data })}
              >
                Force password reset
              </Button>
              <Button
                module="admin"
                variant="secondary"
                onClick={() =>
                  setConfirmAction({
                    type: "role",
                    user: detailQuery.data,
                    newRole: detailQuery.data.role === "citizen" ? "lawyer" : "citizen",
                  })
                }
              >
                Change role
              </Button>
              <Button
                module="admin"
                variant="destructive"
                onClick={() => setConfirmAction({ type: "delete", user: detailQuery.data })}
              >
                Delete user & all data
              </Button>
            </div>
          </div>
        ) : null}
      </Drawer>

      <Modal
        open={Boolean(confirmAction)}
        module="admin"
        title={`Confirm ${confirmAction?.type} — ${confirmAction?.user?.email}`}
        onClose={() => {
          setConfirmAction(null);
          setReason("");
        }}
        footer={
          <>
            <Button module="admin" variant="secondary" onClick={() => setConfirmAction(null)}>
              Cancel
            </Button>
            <Button
              module="admin"
              variant={confirmAction?.type === "delete" ? "destructive" : "primary"}
              disabled={actionMutation.isPending}
              onClick={() =>
                actionMutation.mutate({
                  ...confirmAction,
                  actionReason: reason,
                })
              }
            >
              Confirm
            </Button>
          </>
        }
      >
        <p className="text-sm text-ink-2">
          Target account: <strong>{confirmAction?.user?.email}</strong>
        </p>
        {isDangerous ? (
          <p className="mt-2 rounded-control border border-risk-amberBorder bg-admin-warnBg px-3 py-2 text-xs text-risk-amber">
            Sensitive action: requires an admin login verified within the last 5 minutes.
            If denied, log out and sign in again.
          </p>
        ) : null}
        {actionMutation.isError ? (
          <div className="mt-3"><Toast module="admin" tone="error" message={actionMutation.error.message} /></div>
        ) : null}
        {confirmAction?.type === "role" ? (
          <FormField id="new-role" label="New role" module="admin" className="mt-3">
            <select
              id="new-role"
              value={confirmAction.newRole}
              onChange={(e) => setConfirmAction({ ...confirmAction, newRole: e.target.value })}
              className="ui-input"
            >
              <option value="citizen">citizen</option>
              <option value="lawyer">lawyer</option>
              <option value="admin">admin</option>
            </select>
          </FormField>
        ) : null}
        {confirmAction?.type !== "delete" ? (
          <FormField id="admin-action-reason" label="Reason (recorded in audit log)" module="admin" className="mt-3">
            <input
              id="admin-action-reason"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              className="ui-input"
            />
          </FormField>
        ) : null}
      </Modal>
    </div>
  );
}
