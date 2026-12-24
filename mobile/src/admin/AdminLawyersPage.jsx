import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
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
  Toast,
} from "../components/ui/index.js";
import { adminRequest } from "./adminApi.js";

export default function AdminLawyersPage() {
  const qc = useQueryClient();
  const [rejectTarget, setRejectTarget] = useState(null);
  const [reason, setReason] = useState("");
  const [toast, setToast] = useState("");

  const queueQuery = useQuery({
    queryKey: ["admin-lawyers-pending"],
    queryFn: () => adminRequest("/admin/lawyers/pending"),
  });

  const decisionMutation = useMutation({
    mutationFn: ({ userId, decision, rejectionReason }) =>
      adminRequest(`/admin/lawyers/${userId}/decision`, {
        method: "POST",
        body: { decision, reason: (rejectionReason || "").trim() },
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-lawyers-pending"] });
      qc.invalidateQueries({ queryKey: ["admin-users"] });
      qc.invalidateQueries({ queryKey: ["admin-metrics"] });
      setRejectTarget(null);
      setReason("");
      setToast("Verification decision saved and audited.");
    },
  });

  const items = Array.isArray(queueQuery.data)
    ? queueQuery.data
    : queueQuery.data?.items || [];

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        module="admin"
        title="Lawyer verification queue"
        subtitle="Review Bar Council enrolment details before unlocking the lawyer workspace."
      />
      {toast ? <Toast module="admin" tone="success" message={toast} onDismiss={() => setToast("")} /> : null}
      {decisionMutation.isError ? (
        <Toast
          module="admin"
          tone="error"
          message={decisionMutation.error.message}
          onDismiss={() => decisionMutation.reset()}
        />
      ) : null}
      {queueQuery.isLoading ? (
        <LoadingState />
      ) : queueQuery.isError ? (
        <ErrorState message={queueQuery.error.message} onRetry={() => queueQuery.refetch()} />
      ) : items.length === 0 ? (
        <EmptyState module="admin" title="No pending lawyer verifications" />
      ) : (
        <div className="flex flex-col gap-3">
          {items.map((item) => (
            <Card key={item.user_id} module="admin" className="flex flex-wrap items-start justify-between gap-4 p-5">
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-base font-semibold text-admin-800">{item.full_name}</h2>
                  <Badge module="admin">{item.verification_status}</Badge>
                </div>
                <p className="mt-1 text-sm text-ink-2">
                  {item.email} · {item.enrolment_no} · {item.state_bar_council}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button
                  module="admin"
                  onClick={() => decisionMutation.mutate({ userId: item.user_id, decision: "approve" })}
                >
                  Approve
                </Button>
                <Button
                  module="admin"
                  variant="warn"
                  onClick={() => setRejectTarget({ ...item, decision: "reject" })}
                >
                  Reject
                </Button>
                <Button
                  module="admin"
                  variant="destructive"
                  onClick={() => setRejectTarget({ ...item, decision: "revoke" })}
                >
                  Revoke
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal
        open={Boolean(rejectTarget)}
        module="admin"
        title={`${rejectTarget?.decision === "revoke" ? "Revoke" : "Reject"} — ${rejectTarget?.full_name}`}
        onClose={() => {
          setRejectTarget(null);
          setReason("");
        }}
        footer={
          <>
            <Button module="admin" variant="secondary" onClick={() => setRejectTarget(null)}>Cancel</Button>
            <Button
              module="admin"
              variant="destructive"
              disabled={!reason.trim() || decisionMutation.isPending}
              onClick={() =>
                decisionMutation.mutate({
                  userId: rejectTarget.user_id,
                  decision: rejectTarget.decision,
                  rejectionReason: reason.trim(),
                })
              }
            >
              Confirm
            </Button>
          </>
        }
      >
        <FormField id="reject-reason" label="Reason (required)" module="admin" required>
          <textarea
            id="reject-reason"
            rows={3}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            className="ui-input min-h-[96px] py-2"
          />
        </FormField>
      </Modal>
    </div>
  );
}
