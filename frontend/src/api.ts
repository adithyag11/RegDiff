import type { ChangeReport, QueryResponse } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8000/api";

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    if (res.status >= 500) {
      throw new Error(
        "Something went wrong generating that answer — this can happen when a question " +
          "pulls in an unusually large source section. Try rephrasing, or ask something " +
          "more specific.",
      );
    }
    const text = await res.text();
    throw new Error(`Request failed (${res.status}): ${text}`);
  }
  return res.json();
}

export function runQuery(question: string): Promise<QueryResponse> {
  return post<QueryResponse>("/query", { question });
}

export function getChanges(
  part: string,
  from_date: string,
  to_date: string,
): Promise<ChangeReport> {
  return post<ChangeReport>("/changes", { part, from_date, to_date });
}
