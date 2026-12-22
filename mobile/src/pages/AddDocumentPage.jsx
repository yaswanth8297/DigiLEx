import { Camera, CameraResultType, CameraSource } from "@capacitor/camera";
import { Capacitor } from "@capacitor/core";
import { useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Camera as CameraIcon, FileUp, Image as ImageIcon, X } from "lucide-react";
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { ApiError } from "../api/client.js";
import { uploadDocument } from "../api/documents.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import ErrorState from "../components/ErrorState.jsx";
import { MAX_UPLOAD_BYTES, combineImagesToPdf } from "../features/combineImagesToPdf.js";
import { useAppStore } from "../store/useAppStore.js";

const DOC_TYPES = [
  "other",
  "rent_agreement",
  "legal_notice",
  "loan_agreement",
  "property_document",
  "fir",
  "court_order",
];
const ALLOWED_EXTS = new Set([".pdf", ".docx", ".jpg", ".jpeg", ".png"]);
const IMAGE_EXTS = new Set([".jpg", ".jpeg", ".png"]);

function getExtension(name) {
  const dot = name.lastIndexOf(".");
  return dot >= 0 ? name.slice(dot).toLowerCase() : "";
}

function dataUrlToFile(dataUrl, filename) {
  const [meta, base64] = dataUrl.split(",");
  const mime = meta.match(/:(.*?);/)?.[1] ?? "image/jpeg";
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) {
    bytes[i] = binary.charCodeAt(i);
  }
  return new File([bytes], filename, { type: mime });
}

export default function AddDocumentPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const language = useAppStore((state) => state.language);

  const fileInputRef = useRef(null);
  const galleryInputRef = useRef(null);

  const [selectedFiles, setSelectedFiles] = useState([]);
  const [docTitle, setDocTitle] = useState("");
  const [docType, setDocType] = useState("other");
  const [caseName, setCaseName] = useState("");
  const [errorInfo, setErrorInfo] = useState(null);
  const [uploadStatus, setUploadStatus] = useState(null);
  const [progress, setProgress] = useState(0);

  const isUploading = uploadStatus !== null;

  const validateAndAddFiles = (incoming, imagesOnly = false) => {
    setErrorInfo(null);
    const additions = [];
    for (const file of incoming) {
      const ext = getExtension(file.name);
      const validSet = imagesOnly ? IMAGE_EXTS : ALLOWED_EXTS;
      if (!validSet.has(ext)) {
        setErrorInfo({ key: "errors.UNSUPPORTED_FILE_TYPE", code: "UNSUPPORTED_FILE_TYPE" });
        return;
      }
      if (file.size === 0) {
        setErrorInfo({ key: "errors.EMPTY_FILE", code: "EMPTY_FILE" });
        return;
      }
      if (file.size > MAX_UPLOAD_BYTES) {
        setErrorInfo({ key: "errors.FILE_TOO_LARGE", code: "FILE_TOO_LARGE" });
        return;
      }
      additions.push({
        file,
        isImage: IMAGE_EXTS.has(ext),
        previewUrl: IMAGE_EXTS.has(ext) ? URL.createObjectURL(file) : null,
      });
    }

    if (imagesOnly) {
      // Allow combining multiple photos into one multi-page document.
      setSelectedFiles((prev) => [
        ...prev.filter((item) => item.isImage),
        ...additions,
      ]);
    } else if (additions.length === 1 && !additions[0].isImage) {
      setSelectedFiles(additions);
    } else {
      setSelectedFiles((prev) => [
        ...prev.filter((item) => item.isImage),
        ...additions,
      ]);
    }
  };

  const handleTakePhoto = async () => {
    setErrorInfo(null);
    if (!Capacitor.isNativePlatform()) {
      galleryInputRef.current?.click();
      return;
    }
    try {
      const photo = await Camera.getPhoto({
        quality: 85,
        allowEditing: false,
        resultType: CameraResultType.DataUrl,
        source: CameraSource.Camera,
      });
      if (photo?.dataUrl) {
        const ext = photo.format === "png" ? "png" : "jpg";
        const file = dataUrlToFile(photo.dataUrl, `scan-${Date.now()}.${ext}`);
        validateAndAddFiles([file], true);
      }
    } catch {
      setErrorInfo({ key: "addDocument.cameraDenied", code: null });
    }
  };

  const handleRemoveIndex = (index) => {
    setSelectedFiles((prev) => {
      const target = prev[index];
      if (target?.previewUrl) {
        URL.revokeObjectURL(target.previewUrl);
      }
      return prev.filter((_, idx) => idx !== index);
    });
  };

  const handleClear = () => {
    selectedFiles.forEach((item) => {
      if (item.previewUrl) URL.revokeObjectURL(item.previewUrl);
    });
    setSelectedFiles([]);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setErrorInfo(null);

    if (selectedFiles.length === 0) {
      setErrorInfo({ key: "addDocument.noFileError", code: null });
      return;
    }

    try {
      let fileToUpload = selectedFiles[0].file;
      if (selectedFiles.length > 1) {
        setUploadStatus("combining");
        fileToUpload = await combineImagesToPdf(
          selectedFiles.map((item) => item.file),
          docTitle.trim() || "scanned-document.pdf"
        );
        if (fileToUpload.size > MAX_UPLOAD_BYTES) {
          setUploadStatus(null);
          setErrorInfo({ key: "errors.FILE_TOO_LARGE", code: "FILE_TOO_LARGE" });
          return;
        }
      }

      setProgress(0);
      setUploadStatus("uploading");
      const response = await uploadDocument({
        file: fileToUpload,
        title: docTitle.trim() || undefined,
        docType: docType === "other" ? undefined : docType,
        caseId: caseName.trim() || undefined,
        language,
        onProgress: setProgress,
      });

      queryClient.invalidateQueries({ queryKey: ["documents"] });
      navigate(`/documents/${response.document_id}/processing`, { replace: true });
    } catch (error) {
      setUploadStatus(null);
      if (error instanceof ApiError) {
        setErrorInfo({ key: error.i18nKey, code: error.code });
      } else {
        setErrorInfo({ key: "errors.UNKNOWN", code: null });
      }
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <header className="flex flex-col gap-2">
        <Link
          to="/documents"
          className="inline-flex min-h-[48px] w-fit items-center gap-1.5 text-sm font-semibold text-brand-700"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>{t("common.back")}</span>
        </Link>
        <h1 className="font-serif text-3xl font-normal tracking-[-0.02em] text-ink-primary">{t("addDocument.title")}</h1>
        <p className="text-muted text-base text-ink-muted">{t("addDocument.subtitle")}</p>
      </header>

      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        {errorInfo ? <ErrorState message={t(errorInfo.key)} code={errorInfo.code} /> : null}

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <button
            type="button"
            disabled={isUploading}
            onClick={handleTakePhoto}
            className="surface-card flex min-h-[56px] items-center justify-center gap-2 rounded-control border border-brand-200 bg-brand-50 px-4 py-3 text-sm font-semibold text-brand-900 hover:bg-brand-100"
          >
            <CameraIcon className="h-5 w-5" aria-hidden="true" />
            <span>{t("addDocument.takePhoto")}</span>
          </button>

          <button
            type="button"
            disabled={isUploading}
            onClick={() => galleryInputRef.current?.click()}
            className="surface-card flex min-h-[56px] items-center justify-center gap-2 rounded-control border border-line-strong bg-surface px-4 py-3 text-sm font-semibold text-ink-secondary hover:bg-surface-raised/60"
          >
            <ImageIcon className="h-5 w-5" aria-hidden="true" />
            <span>{t("addDocument.chooseGallery")}</span>
          </button>

          <button
            type="button"
            disabled={isUploading}
            onClick={() => fileInputRef.current?.click()}
            className="surface-card flex min-h-[56px] items-center justify-center gap-2 rounded-control border border-line-strong bg-surface px-4 py-3 text-sm font-semibold text-ink-secondary hover:bg-surface-raised/60"
          >
            <FileUp className="h-5 w-5" aria-hidden="true" />
            <span>{t("addDocument.chooseFile")}</span>
          </button>
        </div>

        <input
          ref={galleryInputRef}
          type="file"
          accept="image/jpeg,image/png,.jpg,.jpeg,.png"
          multiple
          className="hidden"
          onChange={(event) => {
            if (event.target.files?.length) {
              validateAndAddFiles(Array.from(event.target.files), true);
            }
            event.target.value = "";
          }}
        />
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx,.jpg,.jpeg,.png,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,image/jpeg,image/png"
          className="hidden"
          onChange={(event) => {
            if (event.target.files?.length) {
              validateAndAddFiles(Array.from(event.target.files), false);
            }
            event.target.value = "";
          }}
        />

        {selectedFiles.length > 0 ? (
          <section className="surface-card rounded-card border border-line bg-surface p-4">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-ink-primary">
                {t("addDocument.selectedPages", { count: selectedFiles.length })}
              </h2>
              <button
                type="button"
                onClick={handleClear}
                className="min-h-[48px] px-2 text-sm font-semibold text-red-700"
              >
                {t("addDocument.clearPages")}
              </button>
            </div>
            <ul className="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-3">
              {selectedFiles.map((item, idx) => (
                <li
                  key={`${item.file.name}-${idx}`}
                  className="relative overflow-hidden rounded-control border border-line bg-surface-raised/60 p-2"
                >
                  {item.previewUrl ? (
                    <img
                      src={item.previewUrl}
                      alt={item.file.name}
                      className="h-24 w-full rounded-lg object-cover"
                    />
                  ) : (
                    <div className="flex h-24 items-center justify-center rounded-lg bg-brand-50 p-2 text-center text-xs font-semibold text-brand-900">
                      {item.file.name}
                    </div>
                  )}
                  <p className="mt-1 truncate text-xs text-ink-muted">{item.file.name}</p>
                  <button
                    type="button"
                    onClick={() => handleRemoveIndex(idx)}
                    aria-label={t("addDocument.removePage", { num: idx + 1 })}
                    className="absolute right-1 top-1 flex h-8 w-8 items-center justify-center rounded-full bg-slate-900/75 text-white"
                  >
                    <X className="h-4 w-4" aria-hidden="true" />
                  </button>
                </li>
              ))}
            </ul>
          </section>
        ) : null}

        <section className="surface-card flex flex-col gap-4 rounded-card border border-line bg-surface p-5 shadow-soft">
          <div className="flex flex-col gap-1.5">
            <label htmlFor="doc-title" className="text-sm font-semibold text-ink-secondary">
              {t("addDocument.docTitleLabel")}
            </label>
            <input
              id="doc-title"
              type="text"
              value={docTitle}
              onChange={(event) => setDocTitle(event.target.value)}
              placeholder={t("addDocument.docTitlePlaceholder")}
              className="min-h-[48px] w-full rounded-control border border-line-strong bg-surface px-4 text-base text-ink-primary"
            />
          </div>

          <div className="flex flex-col gap-1.5">
            <label htmlFor="doc-type" className="text-sm font-semibold text-ink-secondary">
              {t("addDocument.docTypeLabel")}
            </label>
            <select
              id="doc-type"
              value={docType}
              onChange={(event) => setDocType(event.target.value)}
              className="min-h-[48px] w-full rounded-control border border-line-strong bg-surface px-4 text-base text-ink-primary"
            >
              {DOC_TYPES.map((typeKey) => (
                <option key={typeKey} value={typeKey}>
                  {t(`addDocument.types.${typeKey}`)}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-col gap-1.5">
            <label htmlFor="case-name" className="text-sm font-semibold text-ink-secondary">
              {t("addDocument.caseNameLabel")}
            </label>
            <input
              id="case-name"
              type="text"
              value={caseName}
              onChange={(event) => setCaseName(event.target.value)}
              placeholder={t("addDocument.caseNamePlaceholder")}
              className="min-h-[48px] w-full rounded-control border border-line-strong bg-surface px-4 text-base text-ink-primary"
            />
          </div>
        </section>

        {isUploading ? (
          <div className="surface-card rounded-control border border-brand-200 bg-brand-50 p-4">
            <p className="text-sm font-semibold text-brand-900">
              {uploadStatus === "combining"
                ? t("addDocument.combining")
                : t("addDocument.uploading", { percent: progress })}
            </p>
            <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full bg-brand-100">
              <div
                className="h-full bg-brand-700 transition-all"
                style={{ width: `${uploadStatus === "combining" ? 10 : progress}%` }}
              />
            </div>
          </div>
        ) : null}

        <button
          type="submit"
          disabled={isUploading}
          className="btn-primary min-h-[52px] w-full rounded-control bg-brand-700 px-5 py-3 text-base font-semibold text-white shadow-soft hover:bg-brand-800 disabled:opacity-60"
        >
          {t("addDocument.uploadButton")}
        </button>
      </form>

      <DisclaimerBanner />
    </div>
  );
}
