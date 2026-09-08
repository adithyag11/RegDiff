import type { Citation } from "../types";

const CITE_RE = /\[([0-9]+-[0-9]+(?:\.[0-9A-Za-z]+)*(?:\([a-z0-9]+\))*)\]/g;

export function AnswerText({ text, citations }: { text: string; citations: Citation[] }) {
  const byId = new Map(citations.map((c) => [c.clause_id, c]));
  const parts: (string | { id: string })[] = [];
  let lastIndex = 0;

  for (const match of text.matchAll(CITE_RE)) {
    const index = match.index ?? 0;
    if (index > lastIndex) parts.push(text.slice(lastIndex, index));
    parts.push({ id: match[1] });
    lastIndex = index + match[0].length;
  }
  if (lastIndex < text.length) parts.push(text.slice(lastIndex));

  return (
    <div className="answer-text">
      {parts.map((part, i) =>
        typeof part === "string" ? (
          <span key={i}>{part}</span>
        ) : (
          <span
            key={i}
            className="cite-chip"
            title={byId.get(part.id)?.citation ?? part.id}
          >
            {part.id}
          </span>
        ),
      )}
    </div>
  );
}
