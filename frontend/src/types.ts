export interface Clause {
  id: string;
  title_num: number;
  part: string;
  section: string;
  citation: string;
  heading: string;
  text: string;
  parent_id: string | null;
  level: "part" | "subpart" | "section" | "paragraph";
  as_of: string;
  references: string[];
}

export interface RetrievedClause {
  clause: Clause;
  vector_score: number;
  rerank_score: number | null;
  via_graph_expansion: boolean;
}

export interface Citation {
  clause_id: string;
  citation: string;
  quote: string;
}

export interface ClaimVerification {
  claim: string;
  supported: boolean;
  confidence: number;
  supporting_clause_ids: string[];
  explanation: string;
}

export interface QueryResponse {
  answer: string;
  citations: Citation[];
  claims: ClaimVerification[];
  overall_confidence: number;
  retrieved: RetrievedClause[];
}

export interface ChangedClause {
  clause_id: string;
  citation: string;
  change_type: "added" | "removed" | "modified";
  old_text: string | null;
  new_text: string | null;
  summary: string | null;
  affected_policy_ids: string[];
}

export interface ChangeReport {
  part: string;
  from_date: string;
  to_date: string;
  changes: ChangedClause[];
}
