import { useState } from "react";
import { runQuery } from "../api";
import type { QueryResponse } from "../types";
import { AnswerText } from "./Answer";

const SAMPLE_QUESTIONS = [
  "What must a company disclose about material cybersecurity incidents?",
  "What are the disclosure requirements for a company's principal properties?",
  "When must a company disclose related party transactions?",
];

export function QueryView() {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<QueryResponse | null>(null);

  async function submit(q: string) {
    if (!q.trim() || loading) return;
    setLoading(true);
    setError(null);
    try {
      const res = await runQuery(q);
      setResult(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="panel">
        <div className="search-row">
          <input
            type="text"
            placeholder="Ask a question about SEC Regulation S-K..."
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && submit(question)}
          />
          <button className="primary" onClick={() => submit(question)} disabled={loading}>
            {loading ? "Thinking..." : "Ask"}
          </button>
        </div>
        {!result && (
          <div style={{ marginTop: 12 }}>
            {SAMPLE_QUESTIONS.map((q) => (
              <button
                key={q}
                className="policy-chip"
                style={{ cursor: "pointer", border: "none", marginTop: 6 }}
                onClick={() => {
                  setQuestion(q);
                  submit(q);
                }}
              >
                {q}
              </button>
            ))}
          </div>
        )}
      </div>

      {error && <div className="error-banner" style={{ marginTop: 16 }}>{error}</div>}

      {result && (
        <>
          <div className="section-title">Answer</div>
          <div className="panel">
            <AnswerText text={result.answer} citations={result.citations} />
            <div className="confidence-bar-wrap">
              <span className="mono">grounded: {(result.overall_confidence * 100).toFixed(0)}%</span>
              <div className="confidence-bar">
                <div
                  style={{
                    width: `${result.overall_confidence * 100}%`,
                    background:
                      result.overall_confidence > 0.8
                        ? "var(--good)"
                        : result.overall_confidence > 0.5
                          ? "var(--warn)"
                          : "var(--bad)",
                  }}
                />
              </div>
            </div>
          </div>

          <div className="section-title">Claim-level verification ({result.claims.length})</div>
          {result.claims.map((claim, i) => (
            <div className="claim-card" key={i}>
              <div className="claim-header">
                <span className={`badge ${claim.supported ? "supported" : "unsupported"}`}>
                  {claim.supported ? "Supported" : "Unsupported"}
                </span>
                <span className="mono">{(claim.confidence * 100).toFixed(0)}% confidence</span>
              </div>
              <div className="claim-text">{claim.claim}</div>
              <div className="claim-explanation">{claim.explanation}</div>
              {claim.supporting_clause_ids.length > 0 && (
                <div className="mono" style={{ marginTop: 4 }}>
                  {claim.supporting_clause_ids.join(", ")}
                </div>
              )}
            </div>
          ))}

          <div className="section-title">Sources retrieved ({result.retrieved.length})</div>
          {result.retrieved.map((r) => (
            <div className="source-card" key={r.clause.id}>
              <div className="mono">
                {r.clause.citation}
                {r.via_graph_expansion && (
                  <span className="policy-chip" style={{ marginLeft: 8 }}>
                    via graph
                  </span>
                )}
                {!r.via_graph_expansion && r.rerank_score !== null && (
                  <span className="dim" style={{ marginLeft: 8 }}>
                    rerank {r.rerank_score.toFixed(2)}
                  </span>
                )}
              </div>
              <details>
                <summary>{r.clause.heading}</summary>
                <div className="source-text">{r.clause.text}</div>
              </details>
            </div>
          ))}
        </>
      )}
    </div>
  );
}
