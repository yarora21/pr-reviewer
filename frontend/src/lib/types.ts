export type FindingCategory = "bug" | "security" | "style";
export type FindingSeverity = "critical" | "high" | "medium" | "low" | "info";
export type Recommendation = "approve" | "request_changes" | "comment";
export type ReviewStatus = "pending" | "running" | "complete" | "error";

export type EventType =
  | "FETCHING_PR"
  | "PR_FETCHED"
  | "CHUNKING_DIFF"
  | "DIFF_CHUNKED"
  | "AGENT_STARTED"
  | "AGENT_THINKING"
  | "AGENT_COMPLETE"
  | "SYNTHESIZING"
  | "POSTING_COMMENT"
  | "REVIEW_COMPLETE"
  | "ERROR";

export interface Finding {
  category: FindingCategory;
  severity: FindingSeverity;
  file_path: string;
  line_range: [number, number] | null;
  title: string;
  description: string;
  suggestion: string;
  code_snippet: string | null;
}

export interface ReviewSummary {
  overall_score: number;
  total_findings: number;
  critical_count: number;
  high_count: number;
  medium_count: number;
  low_count: number;
  info_count: number;
  summary_text: string;
  recommendation: Recommendation;
}

export interface PRMetadata {
  pr_number: number;
  title: string;
  author: string;
  repo: string;
  base_branch: string;
  head_branch: string;
  description: string | null;
  files_changed: string[];
  additions: number;
  deletions: number;
}

export interface TraceEvent {
  event_type: EventType;
  timestamp: string;
  agent: string | null;
  message: string;
  data: Record<string, unknown> | null;
}

export interface ReviewResult {
  review_id: string;
  pr_url: string;
  pr_metadata: PRMetadata | null;
  findings: Finding[];
  summary: ReviewSummary | null;
  github_comment_url: string | null;
  status: ReviewStatus;
  error: string | null;
}
