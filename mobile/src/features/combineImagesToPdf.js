import { PDFDocument } from "pdf-lib";

/** Maximum allowed upload size (15 MB) matching PRD FR3. */
export const MAX_UPLOAD_BYTES = 15 * 1024 * 1024;

/**
 * Combine multiple JPG/PNG image files into a single multi-page PDF file.
 *
 * @param {File[]} imageFiles Ordered image files captured by camera or gallery.
 * @param {string} [outputName="scanned-document.pdf"] Name for the generated PDF file.
 * @returns {Promise<File>} Single PDF File ready for POST /api/v1/documents.
 */
export async function combineImagesToPdf(imageFiles, outputName = "scanned-document.pdf") {
  const pdfDoc = await PDFDocument.create();

  for (const file of imageFiles) {
    const bytes = new Uint8Array(await file.arrayBuffer());
    const mime = (file.type || "").toLowerCase();
    const isPng = mime === "image/png" || file.name.toLowerCase().endsWith(".png");

    const embedded = isPng ? await pdfDoc.embedPng(bytes) : await pdfDoc.embedJpg(bytes);
    const page = pdfDoc.addPage([embedded.width, embedded.height]);
    page.drawImage(embedded, {
      x: 0,
      y: 0,
      width: embedded.width,
      height: embedded.height,
    });
  }

  const pdfBytes = await pdfDoc.save();
  const safeName = outputName.toLowerCase().endsWith(".pdf")
    ? outputName
    : `${outputName}.pdf`;
  return new File([pdfBytes], safeName, { type: "application/pdf" });
}
