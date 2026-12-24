import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { Badge, Button, Card, EmptyState, PageHeader, Toast } from "../components/ui/index.js";
import { adminRequest } from "./adminApi.js";

export default function AdminFeedbackPage() {
  const qc = useQueryClient();
  const [toast, setToast] = useState("");
  const query = useQuery({
    queryKey: ["admin-feedback"],
    queryFn: () => adminRequest("/admin/feedback"),
  });

  const resolveMut = useMutation({
    mutationFn: (messageId) =>
      adminRequest(`/admin/feedback/${messageId}/resolve`, {
        method: "POST",
        body: { note: "Reviewed by admin" },
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-feedback"] });
      setToast("Feedback marked resolved.");
    },
  });

  const items = Array.isArray(query.data) ? query.data : query.data?.items || [];

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        module="admin"
        title="Feedback review"
        subtitle="Thumbs-down and reported answers (metadata and cited sources only)."
      />
      {toast ? <Toast module="admin" tone="success" message={toast} onDismiss={() => setToast("")} /> : null}
      {query.isLoading ? (
        <LoadingState />
      ) : query.isError ? (
        <ErrorState message={query.error.message} />
      ) : items.length === 0 ? (
        <EmptyState module="admin" title="No open feedback items" />
      ) : (
        items.map((item) => (
          <Card key={item.message_id || item.id} module="admin" className="flex flex-col gap-2 p-4">
            <div className="flex items-center justify-between gap-2">
              <Badge module="admin" tone="warn">{item.feedback || "report"}</Badge>
              <Button
                module="admin"
                variant="secondary"
                disabled={resolveMut.isPending}
                onClick={() => resolveMut.mutate(item.message_id || item.id)}
              >
                Mark resolved
              </Button>
            </div>
            <p className="text-xs text-ink-3">Message ID: {item.message_id || item.id}</p>
          </Card>
        ))
      )}
    </div>
  );
}
