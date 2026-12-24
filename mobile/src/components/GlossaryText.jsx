import { useMemo } from "react";

function escapeRegex(value) {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

/**
 * Highlight and underline glossary terms inside plain-language text so users
 * can tap a term to open its definition bottom sheet (FR17).
 */
export default function GlossaryText({ text, glossaryItems = [], onTermClick }) {
  const segments = useMemo(() => {
    if (!text || !glossaryItems.length || typeof onTermClick !== "function") {
      return [{ type: "text", value: text ?? "" }];
    }

    const termMap = new Map();
    const candidates = [];
    for (const item of glossaryItems) {
      if (!item?.term || item.term.length < 3) {
        continue;
      }
      const key = item.term.toLowerCase();
      if (!termMap.has(key)) {
        termMap.set(key, item);
        candidates.push(item.term);
      }
      // Also match short base label before parenthetical e.g. "FIR (First...)" -> "FIR"
      const shortTerm = item.term.split("(")[0].trim();
      if (shortTerm.length >= 3) {
        const shortKey = shortTerm.toLowerCase();
        if (!termMap.has(shortKey)) {
          termMap.set(shortKey, item);
          candidates.push(shortTerm);
        }
      }
    }

    if (!candidates.length) {
      return [{ type: "text", value: text }];
    }

    candidates.sort((a, b) => b.length - a.length);
    const pattern = new RegExp(`(${candidates.map(escapeRegex).join("|")})`, "gi");
    const parts = text.split(pattern);

    return parts
      .filter((part) => part.length > 0)
      .map((part) => {
        const matchedItem = termMap.get(part.toLowerCase());
        if (matchedItem) {
          return { type: "term", value: part, item: matchedItem };
        }
        return { type: "text", value: part };
      });
  }, [text, glossaryItems, onTermClick]);

  return (
    <>
      {segments.map((seg, index) => {
        if (seg.type === "term") {
          return (
            <button
              key={`${seg.value}-${index}`}
              type="button"
              onClick={() => onTermClick(seg.item)}
              className="inline rounded font-medium text-citizen-700 underline decoration-citizen-600 decoration-dotted underline-offset-4 hover:bg-citizen-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-citizen-600"
            >
              {seg.value}
            </button>
          );
        }
        return <span key={index}>{seg.value}</span>;
      })}
    </>
  );
}
