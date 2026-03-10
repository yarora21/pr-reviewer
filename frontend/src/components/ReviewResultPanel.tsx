"use client";
import type { ReviewResult } from "@/lib/types";
import FindingCard from "./FindingCard";

interface Props {
  result: ReviewResult | null;
  isComplete: boolean;
}

const RECOMMENDATION_STYLE: Record<string, string> = {
  approve: "bg-green-900/40 border-green-500 text-green-400",
  request_changes: "bg-red-900/40 border-red-500 text-red-400",
  comment: "bg-blue-900/40 border-blue-500 text-blue-400",
};

export default function ReviewResultPanel({ result, isComplete }: Props) {
  if (!isComplete || !result) {
    return (
      <div className="flex items-center justify-center h-full text-gray-500">
        <p className="text-center">
          {isComplete ? "No results available." : "Review results will appear here when complete."}
        </p>
      </div>
    );
  }

  const { summary, findings, github_comment_url } = result;
  const bugFindings = findings.filter((f) => f.category === "bug");
  const securityFindings = findings.filter((f) => f.category === "security");
  const styleFindings = findings.filter((f) => f.category === "style");

  return (
    <div className="flex flex-col h-full overflow-y-auto space-y-4">
      <h2 className="text-lg font-semibold text-white flex-shrink-0">Review Result</h2>

      {summary && (
        <div className={`border rounded-lg p-4 ${RECOMMENDATION_STYLE[summary.recommendation] || RECOMMENDATION_STYLE.comment}`}>
          <div className="flex items-center justify-between mb-2">
            <span className="font-bold text-lg">Score: {summary.overall_score}/10</span>
            <span className="font-semibold capitalize">{summary.recommendation.replace("_", " ")}</span>
          </div>
          <p className="text-sm text-gray-300">{summary.summary_text}</p>
          <div className="flex gap-3 mt-2 text-xs">
            {summary.critical_count > 0 && <span className="text-red-400">🔴 {summary.critical_count} critical</span>}
            {summary.high_count > 0 && <span className="text-orange-400">🟠 {summary.high_count} high</span>}
            {summary.medium_count > 0 && <span className="text-yellow-400">🟡 {summary.medium_count} medium</span>}
            {summary.low_count > 0 && <span className="text-blue-400">🔵 {summary.low_count} low</span>}
            {summary.info_count > 0 && <span className="text-gray-400">⚪ {summary.info_count} info</span>}
          </div>
        </div>
      )}

      {github_comment_url && (
        <a
          href={github_comment_url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-sm text-blue-400 hover:text-blue-300 underline"
        >
          View comment on GitHub →
        </a>
      )}

      {[
        { label: "🐛 Bug Issues", items: bugFindings },
        { label: "🔒 Security Issues", items: securityFindings },
        { label: "✨ Style Issues", items: styleFindings },
      ].map(({ label, items }) =>
        items.length > 0 ? (
          <div key={label}>
            <h3 className="text-sm font-semibold text-gray-300 mb-2">
              {label} ({items.length})
            </h3>
            <div className="space-y-2">
              {items.map((f, i) => (
                <FindingCard key={i} finding={f} />
              ))}
            </div>
          </div>
        ) : null
      )}

      {findings.length === 0 && (
        <div className="text-center text-green-400 py-8">
          <div className="text-4xl mb-2">✅</div>
          <p className="font-semibold">No issues found!</p>
          <p className="text-sm text-gray-400">The code looks great.</p>
        </div>
      )}
    </div>
  );
}
