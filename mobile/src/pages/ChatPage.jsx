import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  Flag,
  Loader2,
  Mic,
  MicOff,
  Send,
  ThumbsDown,
  ThumbsUp,
  Volume2,
  VolumeX,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { getChatHistory, sendChatQuestion, submitMessageFeedback } from "../api/chat.js";
import { ApiError } from "../api/client.js";
import { getDocument } from "../api/documents.js";
import CitationSheet from "../components/CitationSheet.jsx";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import ErrorState from "../components/ErrorState.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import LoadingState from "../components/LoadingState.jsx";
import {
  listenWithNativeSpeech,
  speakWithNativeTts,
  stopNativeSpeech,
  stopNativeTts,
} from "../features/voice.js";
import { useAppStore } from "../store/useAppStore.js";

export default function ChatPage() {
  const { documentId } = useParams();
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const language = useAppStore((state) => state.language);

  const [question, setQuestion] = useState("");
  const [sending, setSending] = useState(false);
  const [errorInfo, setErrorInfo] = useState(null);
  const [voiceNotice, setVoiceNotice] = useState(null);
  const [listening, setListening] = useState(false);
  const [speakingId, setSpeakingId] = useState(null);
  const [selectedCitation, setSelectedCitation] = useState(null);
  const [feedbackState, setFeedbackState] = useState({});
  const endRef = useRef(null);

  const docQuery = useQuery({
    queryKey: ["document", documentId],
    queryFn: ({ signal }) => getDocument(documentId, signal),
    enabled: Boolean(documentId),
  });

  const historyQuery = useQuery({
    queryKey: ["chat-history", documentId],
    queryFn: () => getChatHistory(documentId),
    enabled: Boolean(documentId),
  });

  const messages = historyQuery.data?.messages ?? [];

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, sending]);

  useEffect(() => () => {
    stopNativeSpeech();
    stopNativeTts();
  }, []);

  const handleSend = async (event) => {
    event?.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || sending || !documentId) {
      return;
    }
    setErrorInfo(null);
    setVoiceNotice(null);
    setSending(true);
    try {
      await sendChatQuestion(documentId, trimmed, language);
      setQuestion("");
      await queryClient.invalidateQueries({ queryKey: ["chat-history", documentId] });
    } catch (error) {
      setErrorInfo(
        error instanceof ApiError
          ? { key: error.i18nKey, code: error.code }
          : { key: "errors.UNKNOWN", code: null }
      );
    } finally {
      setSending(false);
    }
  };

  const handleVoiceInput = async () => {
    setVoiceNotice(null);
    if (listening) {
      stopNativeSpeech();
      setListening(false);
      return;
    }
    setListening(true);
    const result = await listenWithNativeSpeech(language);
    setListening(false);
    if (result.ok) {
      setQuestion((prev) => (prev ? `${prev} ${result.text}` : result.text));
    } else {
      setVoiceNotice(t(result.errorKey));
    }
  };

  const handleToggleSpeak = async (msg) => {
    setVoiceNotice(null);
    if (speakingId === msg.id) {
      await stopNativeTts();
      setSpeakingId(null);
      return;
    }
    setSpeakingId(msg.id);
    const res = await speakWithNativeTts(msg.text, msg.language === "te" ? "te" : "en");
    if (!res.ok) {
      setSpeakingId(null);
      setVoiceNotice(t(res.errorKey));
    } else {
      setSpeakingId(null);
    }
  };

  const handleFeedback = async (messageId, rating) => {
    try {
      const reason = rating === "report" ? "user_report" : undefined;
      const saved = await submitMessageFeedback(messageId, rating, reason);
      setFeedbackState((prev) => ({ ...prev, [messageId]: saved.feedback }));
    } catch (error) {
      setErrorInfo(
        error instanceof ApiError
          ? { key: error.i18nKey, code: error.code }
          : { key: "errors.UNKNOWN", code: null }
      );
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <header className="flex flex-col gap-2">
        <Link
          to="/ask"
          className="inline-flex min-h-[44px] w-fit items-center gap-1.5 text-sm font-medium text-brand-700 hover:text-brand-800"
        >
          <ArrowLeft className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
          <span>{t("chat.backToDocs")}</span>
        </Link>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-xs font-medium text-ink-muted">{t("chat.title")}</p>
            <h1 className="mt-0.5 font-serif text-2xl font-normal tracking-[-0.02em] text-ink-primary sm:text-3xl">
              {docQuery.data?.title ?? t("chat.title")}
            </h1>
          </div>
          <LanguageToggle />
        </div>
      </header>

      <DisclaimerBanner />

      {errorInfo ? <ErrorState message={t(errorInfo.key)} code={errorInfo.code} /> : null}
      {voiceNotice ? (
        <p
          role="status"
          className="rounded-control border border-risk-amberBorder bg-risk-amberBg px-4 py-3 text-sm font-medium text-risk-amberText"
        >
          {voiceNotice}
        </p>
      ) : null}

      {historyQuery.isLoading ? (
        <LoadingState />
      ) : historyQuery.isError ? (
        <ErrorState
          message={t(
            historyQuery.error instanceof ApiError
              ? historyQuery.error.i18nKey
              : "errors.UNKNOWN"
          )}
          onRetry={() => historyQuery.refetch()}
        />
      ) : (
        <div className="flex flex-col gap-3 pb-28">
          {messages.length === 0 ? (
            <p className="surface-card rounded-card border border-dashed border-line-strong bg-surface p-6 text-center text-base text-ink-muted">
              {t("chat.emptyPrompt")}
            </p>
          ) : null}

          {messages.map((msg) => {
            const isUser = msg.role === "user";
            const currentFeedback = feedbackState[msg.id] ?? msg.feedback;
            return (
              <article
                key={msg.id}
                className={`surface-card flex flex-col gap-2 rounded-card border p-4 shadow-soft ${
                  isUser
                    ? "ml-6 border-brand-200 bg-brand-50 text-brand-950"
                    : "mr-2 border-line bg-surface text-ink-primary"
                }`}
              >
                <p className="text-base leading-relaxed">{msg.text}</p>

                {!isUser && msg.sources && msg.sources.length > 0 ? (
                  <div className="mt-1 flex flex-wrap items-center gap-2">
                    <span className="text-xs font-semibold text-ink-muted">
                      {t("chat.citationsLabel")}:
                    </span>
                    {msg.sources.map((src) => (
                      <button
                        key={src.source_id}
                        type="button"
                        onClick={() => setSelectedCitation(src)}
                        className="min-h-[48px] rounded-full border border-brand-300 bg-brand-50 px-3.5 py-2 text-xs font-semibold text-brand-800 hover:bg-brand-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-700"
                      >
                        [{src.source_id}]{" "}
                        {src.kind === "law_chunk"
                          ? src.section ?? src.law_name
                          : `P${src.page_no ?? "?"} C${src.clause_no ?? "?"}`}
                      </button>
                    ))}
                  </div>
                ) : null}

                {!isUser ? (
                  <div className="mt-1 flex flex-wrap items-center gap-2 border-t border-line pt-2">
                    <button
                      type="button"
                      onClick={() => handleToggleSpeak(msg)}
                      aria-label={
                        speakingId === msg.id ? t("chat.stopSpeaking") : t("chat.readAloud")
                      }
                      className="inline-flex min-h-[48px] items-center gap-1 rounded-control border border-line px-3 text-xs font-semibold text-ink-secondary hover:bg-surface-raised/60"
                    >
                      {speakingId === msg.id ? (
                        <VolumeX className="h-4 w-4" aria-hidden="true" />
                      ) : (
                        <Volume2 className="h-4 w-4" aria-hidden="true" />
                      )}
                      <span>
                        {speakingId === msg.id ? t("chat.stopSpeaking") : t("chat.readAloud")}
                      </span>
                    </button>

                    <button
                      type="button"
                      onClick={() => handleFeedback(msg.id, "up")}
                      aria-label={t("chat.thumbsUp")}
                      aria-pressed={currentFeedback === "up"}
                      className={`flex min-h-[48px] min-w-[48px] items-center justify-center rounded-control border ${
                        currentFeedback === "up"
                          ? "border-risk-greenBorder bg-risk-greenBg text-risk-greenText"
                          : "border-line text-ink-secondary hover:bg-surface-raised/60"
                      }`}
                    >
                      <ThumbsUp className="h-4 w-4" aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleFeedback(msg.id, "down")}
                      aria-label={t("chat.thumbsDown")}
                      aria-pressed={currentFeedback === "down"}
                      className={`flex min-h-[48px] min-w-[48px] items-center justify-center rounded-control border ${
                        currentFeedback === "down"
                          ? "border-risk-amberBorder bg-risk-amberBg text-risk-amberText"
                          : "border-line text-ink-secondary hover:bg-surface-raised/60"
                      }`}
                    >
                      <ThumbsDown className="h-4 w-4" aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleFeedback(msg.id, "report")}
                      aria-label={t("chat.report")}
                      aria-pressed={String(currentFeedback ?? "").startsWith("report")}
                      className={`inline-flex min-h-[48px] items-center gap-1 rounded-control border px-3 text-xs font-semibold ${
                        String(currentFeedback ?? "").startsWith("report")
                          ? "border-risk-redBorder bg-risk-redBg text-risk-redText"
                          : "border-line text-ink-secondary hover:bg-surface-raised/60"
                      }`}
                    >
                      <Flag className="h-4 w-4" aria-hidden="true" />
                      <span>{t("chat.report")}</span>
                    </button>
                    {currentFeedback ? (
                      <span className="text-xs font-medium text-ink-muted">
                        {t("chat.feedbackSaved")}
                      </span>
                    ) : null}
                  </div>
                ) : null}
              </article>
            );
          })}

          {sending ? (
            <div className="flex items-center gap-2 rounded-card border border-brand-100 bg-brand-50 px-4 py-3 text-sm font-medium text-brand-900">
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              <span>{t("chat.thinking")}</span>
            </div>
          ) : null}
          <div ref={endRef} className="scroll-mb-36" />
        </div>
      )}

      {createPortal(
        <form
          onSubmit={handleSend}
          className="surface-card fixed inset-x-0 bottom-[calc(57px+env(safe-area-inset-bottom,0px))] z-30 border-t border-line bg-surface/95 backdrop-blur lg:bottom-0 lg:left-[248px]"
        >
          <div className="mx-auto flex w-full max-w-5xl flex-col gap-1.5 px-4 py-2.5 sm:px-6 lg:px-10">
            {listening ? (
              <p role="status" className="flex items-center gap-1.5 text-xs font-medium text-risk-redText">
                <span className="h-2 w-2 rounded-full bg-risk-redText" aria-hidden="true" />
                {t("chat.listening")}
              </p>
            ) : null}
            <div className="flex items-end gap-2">
              <button
                type="button"
                onClick={handleVoiceInput}
                disabled={sending}
                aria-label={listening ? t("chat.stopListening") : t("chat.voiceInput")}
                aria-pressed={listening}
                className={`flex min-h-[48px] min-w-[48px] shrink-0 items-center justify-center rounded-control border transition-colors ${
                  listening
                    ? "border-risk-redBorder bg-risk-redBg text-risk-redText"
                    : "border-line-strong bg-surface text-ink-secondary hover:bg-surface-raised hover:text-ink-primary"
                }`}
              >
                {listening ? (
                  <MicOff className="h-[18px] w-[18px]" strokeWidth={1.6} aria-hidden="true" />
                ) : (
                  <Mic className="h-[18px] w-[18px]" strokeWidth={1.6} aria-hidden="true" />
                )}
              </button>

              <textarea
                rows={1}
                enterKeyHint="send"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                onKeyDown={(event) => {
                  if (
                    event.key === "Enter" &&
                    !event.shiftKey &&
                    !event.nativeEvent?.isComposing
                  ) {
                    event.preventDefault();
                    handleSend();
                  }
                }}
                placeholder={t("chat.inputPlaceholder")}
                aria-label={t("chat.inputPlaceholder")}
                className="ui-input max-h-32 flex-1 resize-y py-2.5"
              />

              <button
                type="submit"
                disabled={sending || !question.trim()}
                aria-label={t("chat.send")}
                className="ui-btn-primary min-w-[48px] shrink-0 px-0"
              >
                <Send className="h-[18px] w-[18px]" strokeWidth={1.6} aria-hidden="true" />
              </button>
            </div>
          </div>
        </form>,
        document.body
      )}

      <CitationSheet citation={selectedCitation} onClose={() => setSelectedCitation(null)} />
    </div>
  );
}
