import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { Button, Card, EmptyState, FormField, PageHeader, Toast } from "../components/ui/index.js";
import { adminRequest } from "./adminApi.js";

export default function AdminAnnouncementsPage() {
  const qc = useQueryClient();
  const [textEn, setTextEn] = useState("");
  const [textTe, setTextTe] = useState("");
  const [startsAt, setStartsAt] = useState("");
  const [endsAt, setEndsAt] = useState("");
  const [toast, setToast] = useState("");

  const query = useQuery({
    queryKey: ["admin-announcements"],
    queryFn: () => adminRequest("/admin/announcements"),
  });

  const createMut = useMutation({
    mutationFn: () =>
      adminRequest("/admin/announcements", {
        method: "POST",
        body: {
          text_en: textEn.trim(),
          text_te: textTe.trim(),
          starts_at: new Date(startsAt).toISOString(),
          ends_at: new Date(endsAt).toISOString(),
        },
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-announcements"] });
      setTextEn("");
      setTextTe("");
      setToast("Announcement scheduled.");
    },
  });

  const deleteMut = useMutation({
    mutationFn: (id) => adminRequest(`/admin/announcements/${id}`, { method: "DELETE" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["admin-announcements"] }),
  });

  const items = Array.isArray(query.data) ? query.data : query.data?.items || [];

  return (
    <div className="flex flex-col gap-5">
      <PageHeader module="admin" title="Announcements" subtitle="Schedule bilingual banners for all users." />
      {toast ? <Toast module="admin" tone="success" message={toast} onDismiss={() => setToast("")} /> : null}
      {createMut.isError ? <Toast module="admin" tone="error" message={createMut.error.message} /> : null}
      {deleteMut.isError ? <Toast module="admin" tone="error" message={deleteMut.error.message} /> : null}
      <Card module="admin" className="grid gap-3 p-5 md:grid-cols-2">
        <FormField id="ann-en" label="English text" module="admin" required>
          <input id="ann-en" value={textEn} onChange={(e) => setTextEn(e.target.value)} className="ui-input" />
        </FormField>
        <FormField id="ann-te" label="Telugu text" module="admin" required>
          <input id="ann-te" value={textTe} onChange={(e) => setTextTe(e.target.value)} className="ui-input" />
        </FormField>
        <FormField id="ann-start" label="Starts at (ISO)" module="admin" required>
          <input id="ann-start" type="datetime-local" value={startsAt} onChange={(e) => setStartsAt(e.target.value)} className="ui-input" />
        </FormField>
        <FormField id="ann-end" label="Ends at (ISO)" module="admin" required>
          <input id="ann-end" type="datetime-local" value={endsAt} onChange={(e) => setEndsAt(e.target.value)} className="ui-input" />
        </FormField>
        <Button
          module="admin"
          className="w-fit"
          disabled={!textEn.trim() || !textTe.trim() || !startsAt || !endsAt || createMut.isPending}
          onClick={() => createMut.mutate()}
        >
          Schedule announcement
        </Button>
      </Card>

      {query.isLoading ? (
        <LoadingState />
      ) : query.isError ? (
        <ErrorState message={query.error.message} />
      ) : items.length === 0 ? (
        <EmptyState module="admin" title="No announcements scheduled" />
      ) : (
        items.map((a) => (
          <Card key={a.id} module="admin" className="flex items-start justify-between gap-3 p-4">
            <div>
              <p className="font-medium text-ink">{a.text_en}</p>
              <p className="text-sm text-ink-2">{a.text_te}</p>
              <p className="mt-1 text-xs text-ink-3">{a.starts_at} → {a.ends_at}</p>
            </div>
            <Button module="admin" variant="destructive" onClick={() => deleteMut.mutate(a.id)}>
              Delete
            </Button>
          </Card>
        ))
      )}
    </div>
  );
}
