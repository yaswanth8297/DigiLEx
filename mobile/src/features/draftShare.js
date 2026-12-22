import { Capacitor } from "@capacitor/core";
import { Directory, Filesystem } from "@capacitor/filesystem";
import { Share } from "@capacitor/share";
import { PDFDocument, StandardFonts, rgb } from "pdf-lib";

function bytesToBase64(bytes) {
  let binary = "";
  const chunkSize = 0x8000;
  for (let i = 0; i < bytes.length; i += chunkSize) {
    binary += String.fromCharCode(...bytes.subarray(i, i + chunkSize));
  }
  return window.btoa(binary);
}

function sanitizeFileName(title) {
  const cleaned = String(title || "digilex-draft")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 40);
  return cleaned || "digilex-draft";
}

function containsNonLatin(text) {
  for (let i = 0; i < text.length; i += 1) {
    if (text.charCodeAt(i) > 255) {
      return true;
    }
  }
  return false;
}

function wrapTextLines(text, maxChars = 84) {
  const result = [];
  const paragraphs = String(text ?? "").replace(/\r\n/g, "\n").split("\n");
  for (const para of paragraphs) {
    if (!para.trim()) {
      result.push("");
      continue;
    }
    const words = para.split(/\s+/);
    let current = "";
    for (const word of words) {
      const candidate = current ? `${current} ${word}` : word;
      if (candidate.length > maxChars && current) {
        result.push(current);
        current = word;
      } else {
        current = candidate;
      }
    }
    if (current) {
      result.push(current);
    }
  }
  return result;
}

/**
 * Share an edited draft as plain text via Android Share sheet or browser share/download (FR20).
 *
 * @param {string} title Draft title.
 * @param {string} text Full draft text including disclaimer.
 * @returns {Promise<"shared" | "copied" | "downloaded">} Outcome indicator for UI status message.
 */
export async function shareDraftAsText(title, text) {
  const content = `${title}\n\n${text}`;
  if (Capacitor.isNativePlatform()) {
    await Share.share({
      title,
      text: content,
      dialogTitle: title,
    });
    return "shared";
  }

  if (typeof navigator !== "undefined" && typeof navigator.share === "function") {
    try {
      await navigator.share({ title, text: content });
      return "shared";
    } catch {
      // Fall through to clipboard/download if user cancels or browser blocks share.
    }
  }

  if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(content);
      return "copied";
    } catch {
      // Fall through to .txt download.
    }
  }

  const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${sanitizeFileName(title)}.txt`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
  return "downloaded";
}

/**
 * Export and share an edited draft as a PDF file (FR20).
 *
 * Uses pdf-lib standard fonts for Latin/English text. If non-Latin script (e.g. Telugu)
 * is present, returns `{ ok: false, reason: "non_latin" }` so the caller can guide
 * the user to share as UTF-8 text instead of generating corrupted PDF glyphs.
 *
 * @param {string} title Draft heading.
 * @param {string} bodyText Edited draft text.
 * @param {string} disclaimer Legal disclaimer appended as footer.
 * @returns {Promise<{ ok: true, mode: "shared" | "downloaded" } | { ok: false, reason: "non_latin" }>}
 */
export async function shareDraftAsPdf(title, bodyText, disclaimer) {
  const combined = `${title}\n\n${bodyText}\n\n${disclaimer}`;
  if (containsNonLatin(combined)) {
    return { ok: false, reason: "non_latin" };
  }

  const pdfDoc = await PDFDocument.create();
  const font = await pdfDoc.embedFont(StandardFonts.Helvetica);
  const bold = await pdfDoc.embedFont(StandardFonts.HelveticaBold);

  const pageWidth = 595.28; // A4 width in pt
  const pageHeight = 841.89; // A4 height in pt
  const margin = 48;
  const bodySize = 11;
  const lineHeight = 16;

  let page = pdfDoc.addPage([pageWidth, pageHeight]);
  let y = pageHeight - margin;

  const titleLines = wrapTextLines(title, 62);
  for (const line of titleLines) {
    page.drawText(line, {
      x: margin,
      y,
      size: 15,
      font: bold,
      color: rgb(0.06, 0.09, 0.16),
    });
    y -= 20;
  }
  y -= 10;

  const bodyLines = wrapTextLines(bodyText, 82);
  for (const line of bodyLines) {
    if (y < margin + 40) {
      page = pdfDoc.addPage([pageWidth, pageHeight]);
      y = pageHeight - margin;
    }
    if (line) {
      page.drawText(line, {
        x: margin,
        y,
        size: bodySize,
        font,
        color: rgb(0.12, 0.16, 0.23),
      });
    }
    y -= lineHeight;
  }

  y -= 14;
  if (y < margin + 32) {
    page = pdfDoc.addPage([pageWidth, pageHeight]);
    y = pageHeight - margin;
  }
  const discLines = wrapTextLines(`Disclaimer: ${disclaimer}`, 88);
  for (const line of discLines) {
    page.drawText(line, {
      x: margin,
      y,
      size: 9,
      font: bold,
      color: rgb(0.35, 0.25, 0.05),
    });
    y -= 13;
  }

  const pdfBytes = await pdfDoc.save();
  const filename = `${sanitizeFileName(title)}.pdf`;

  if (Capacitor.isNativePlatform()) {
    const written = await Filesystem.writeFile({
      path: filename,
      data: bytesToBase64(pdfBytes),
      directory: Directory.Cache,
      recursive: true,
    });
    await Share.share({
      title,
      url: written.uri,
      dialogTitle: title,
    });
    return { ok: true, mode: "shared" };
  }

  const blob = new Blob([pdfBytes], { type: "application/pdf" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
  return { ok: true, mode: "downloaded" };
}
