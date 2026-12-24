import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, MessageSquareText, Send } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { askCaseChat, getCaseChatHistory } from "../../api/lawyer.js";
import ErrorState from "../ErrorState.jsx";
import { Button, Card, EmptyState } from "../ui/index.js";

export default function LawyerChatTab({ caseId, language, onOpenCitation, isOffline = false }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [question, setQuestion] = useState("");

  const historyQuery = useQuery({
    queryKey: ["lawyer-case-chat", caseId],
    queryFn: () => getCaseChatHistory(caseId),
    enabled: !isOffline,
  });

  const askMutation = useMutation({
    mutationFn: (q) => askCaseChat(caseId, { question: q, lang: language }),
    onSuccess: () => {
      setQuestion("");
      qc.invalidateQueries({ queryKey: ["lawyer-case-chat", caseId] });
    },
  });

  const messages = historyQuery.data?.messages || [];

  const handleSubmit = (e) => {
    e.preventDefault();
    const trimmed = question.trim();
    if (trimmed.length < 2 || isOffline || askMutation.isPending) return;
    askMutation.mutate(trimmed);
  };

  return (
    <div className="flex flex-col gap-4">
      <p className="border-l-2 border-lawyer-700 pl-3.5 text-sm text-ink-2">
        {t("lawyer.chat.disclaimer")}
      </p>

      {askMutation.isError ? <ErrorState message={t("errors.UNKNOWN")} /> : null}

      <Card module="lawyer" className="flex min-h-[280px] flex-col gap-3 p-4">
        {messages.length === 0 ? (
          <EmptyState
            module="lawyer"
            icon={MessageSquareText}
            title={t("lawyer.chat.emptyTitle")}
            className="border-0 bg-transparent py-10"
          />
        ) : (
          <div className="flex flex-col gap-3">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`max-w-[85%] rounded-card px-4 py-3 text-base ${
                  msg.role === "user"
                    ? "self-end bg-lawyer-700 text-white"
                    : "self-start border border-line bg-page text-ink"
                }`}
              >
                <p className="whitespace-pre-wrap">{msg.text}</p>
                {Array.isArray(msg.sources) && msg.sources.length > 0 ? (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {msg.sources.map((src, idx) => (
                      <button
                        key={`${src.source_id || idx}-${idx}`}
                        type="button"
                        onClick={() => onOpenCitation?.(src)}
                        className="focus-lawyer inline-flex min-h-[28px] items-center rounded-pill border border-line bg-lawyer-50 px-2.5 text-xs font-medium text-lawyer-900 hover:bg-lawyer-100"
                      >
                        {src.kind === "law_chunk"
                          ? `${src.law_name || "Law"} ${src.section || ""}`
                          : `${src.document_title || "Doc"} p.${src.page_no || "?"} cl.${src.clause_no || "?"}`}
                      </button>
                    ))}
                  </div>
                ) : null}
              </div>
            ))}
          </div>
        )}

        {askMutation.isPending ? (
          <div className="inline-flex items-center gap-2 text-sm text-ink-3">
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
            <span>{t("lawyer.chat.thinking")}</span>
          </div>
        ) : null}
      </Card>

      <form onSubmit={handleSubmit} className="flex items-end gap-2">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          disabled={isOffline}
          placeholder={t("lawyer.chat.placeholder")}
          aria-label={t("lawyer.chat.placeholder")}
          className="ui-input flex-1"
        />
        <Button
          type="submit"
          module="lawyer"
          disabled={isOffline || question.trim().length < 2 || askMutation.isPending}
        >
          <Send className="h-4 w-4" aria-hidden="true" />
          <span>{t("lawyer.chat.send")}</span>
        </Button>
      </form>
    </div>
  );
}
