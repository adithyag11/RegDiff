import { useState } from "react";
import { ChangesView } from "./components/ChangesView";
import { QueryView } from "./components/QueryView";

type Tab = "ask" | "changes";

export default function App() {
  const [tab, setTab] = useState<Tab>("ask");

  return (
    <>
      <header className="app-header">
        <h1>RegDiff</h1>
        <p>
          Compliance RAG over SEC Regulation S-K (17 CFR Part 229) — graph-aware retrieval with
          claim-level answer verification and regulatory change detection.
        </p>
      </header>

      <nav className="tabs">
        <button className={tab === "ask" ? "active" : ""} onClick={() => setTab("ask")}>
          Ask
        </button>
        <button className={tab === "changes" ? "active" : ""} onClick={() => setTab("changes")}>
          Changes
        </button>
      </nav>

      {tab === "ask" ? <QueryView /> : <ChangesView />}
    </>
  );
}
