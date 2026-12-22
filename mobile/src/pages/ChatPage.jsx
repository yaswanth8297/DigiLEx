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
    <div className="flex flex-col gap-4">
      <header className="flex flex-col gap-2">
        <Link
          to="/ask"
          className="inline-flex min-h-[48px] w-fit items-center gap-1.5 text-sm font-semibold text-brand-700"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>{t("chat.backToDocs")}</span>
        </Link>
        <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">
              {t("chat.title")}
            </p>
            <h1 className="text-xl font-bold text-slate-900">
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
          className="rounded-xl border border-risk-amberBorder bg-risk-amberBg px-4 py-3 text-sm font-medium text-risk-amberText"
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
            <p className="surface-card rounded-2xl border border-dashed border-slate-300 bg-white p-6 text-center text-base text-slate-600">
              {t("chat.emptyPrompt")}
            </p>
          ) : null}

          {messages.map((msg) => {
            const isUser = msg.role === "user";
            const currentFeedback = feedbackState[msg.id] ?? msg.feedback;
            return (
              <article
                key={msg.id}
                className={`surface-card flex flex-col gap-2 rounded-2xl border p-4 shadow-sm ${
                  isUser
                    ? "ml-6 border-brand-200 bg-brand-50 text-brand-950"
                    : "mr-2 border-slate-200 bg-white text-slate-900"
                }`}
              >
                <p className="text-base leading-relaxed">{msg.text}</p>

                {!isUser && msg.sources && msg.sources.length > 0 ? (
                  <div className="mt-1 flex flex-wrap items-center gap-2">
                    <span className="text-xs font-semibold uppercase text-slate-500">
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
                  <div className="mt-1 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-2">
                    <button
                      type="button"
                      onClick={() => handleToggleSpeak(msg)}
                      aria-label={
                        speakingId === msg.id ? t("chat.stopSpeaking") : t("chat.readAloud")
                      }
                      className="inline-flex min-h-[48px] items-center gap-1 rounded-xl border border-slate-200 px-3 text-xs font-semibold text-slate-700 hover:bg-slate-50"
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
                      className={`flex min-h-[48px] min-w-[48px] items-center justify-center rounded-xl border ${
                        currentFeedback === "up"
                          ? "border-risk-greenBorder bg-risk-greenBg text-risk-greenText"
                          : "border-slate-200 text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      <ThumbsUp className="h-4 w-4" aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleFeedback(msg.id, "down")}
                      aria-label={t("chat.thumbsDown")}
                      aria-pressed={currentFeedback === "down"}
                      className={`flex min-h-[48px] min-w-[48px] items-center justify-center rounded-xl border ${
                        currentFeedback === "down"
                          ? "border-risk-amberBorder bg-risk-amberBg text-risk-amberText"
                          : "border-slate-200 text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      <ThumbsDown className="h-4 w-4" aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleFeedback(msg.id, "report")}
                      aria-label={t("chat.report")}
                      aria-pressed={String(currentFeedback ?? "").startsWith("report")}
                      className={`inline-flex min-h-[48px] items-center gap-1 rounded-xl border px-3 text-xs font-semibold ${
                        String(currentFeedback ?? "").startsWith("report")
                          ? "border-risk-redBorder bg-risk-redBg text-risk-redText"
                          : "border-slate-200 text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      <Flag className="h-4 w-4" aria-hidden="true" />
                      <span>{t("chat.report")}</span>
                    </button>
                    {currentFeedback ? (
                      <span className="text-xs font-medium text-slate-500">
                        {t("chat.feedbackSaved")}
                      </span>
                    ) : null}
                  </div>
                ) : null}
              </article>
            );
          })}

          {sending ? (
            <div className="flex items-center gap-2 rounded-2xl border border-brand-100 bg-brand-50 px-4 py-3 text-sm font-medium text-brand-900">
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              <span>{t("chat.thinking")}</span>
            </div>
          ) : null}
          <div ref={endRef} className="scroll-mb-36" />
        </div>
      )}

      <form
        onSubmit={handleSend}
        className="surface-card fixed inset-x-0 bottom-[calc(57px+env(safe-area-inset-bottom,0px))] z-10 border-t border-slate-200 bg-white/95 shadow-sm backdrop-blur"
      >
        <div className="mx-auto flex w-full max-w-xl flex-col gap-1.5 px-4 py-2">
          {listening ? (
            <p role="status" className="text-xs font-semibold text-risk-redText">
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
              className={`flex min-h-[48px] min-w-[48px] shrink-0 items-center justify-center rounded-xl border ${
                listening
                  ? "animate-pulse border-risk-redBorder bg-risk-redBg text-risk-redText"
                  : "border-slate-300 bg-white text-slate-800 hover:bg-slate-50"
              }`}
            >
              {listening ? (
                <MicOff className="h-5 w-5" aria-hidden="true" />
              ) : (
                <Mic className="h-5 w-5" aria-hidden="true" />
              )}
            </button>

            <textarea
              rows={1}
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder={t("chat.inputPlaceholder")}
              aria-label={t("chat.inputPlaceholder")}
              className="max-h-32 min-h-[48px] flex-1 resize-y rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-base text-slate-900 focus:border-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-200"
            />

            <button
              type="submit"
              disabled={sending || !question.trim()}
              aria-label={t("chat.send")}
              className="btn-primary flex min-h-[48px] min-w-[48px] shrink-0 items-center justify-center rounded-xl bg-brand-700 text-white hover:bg-brand-800 disabled:opacity-50"
            >
              <Send className="h-5 w-5" aria-hidden="true" />
            </button>
          </div>
        </div>
      </form>

      <CitationSheet citation={selectedCitation} onClose={() => setSelectedCitation(null)} />
    </div>
  );
}
