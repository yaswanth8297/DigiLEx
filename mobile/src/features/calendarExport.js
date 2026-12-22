import { Capacitor } from "@capacitor/core";
import { Directory, Encoding, Filesystem } from "@capacitor/filesystem";
import { Share } from "@capacitor/share";

/**
 * Save an .ics calendar file and open the phone share/calendar sheet (or download on web).
 *
 * @param {string} icsContent RFC 5545 calendar text.
 * @param {string} filename Output filename ending in .ics.
 * @param {string} shareTitle Title for Android share sheet.
 * @returns {Promise<void>}
 */
export async function exportAndOpenIcs(icsContent, filename, shareTitle) {
  const safeName = filename.endsWith(".ics") ? filename : `${filename}.ics`;

  if (Capacitor.isNativePlatform()) {
    const written = await Filesystem.writeFile({
      path: safeName,
      data: icsContent,
      directory: Directory.Cache,
      encoding: Encoding.UTF8,
    });
    await Share.share({
      title: shareTitle,
      url: written.uri,
      dialogTitle: shareTitle,
    });
    return;
  }

  const blob = new Blob([icsContent], { type: "text/calendar;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = safeName;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
