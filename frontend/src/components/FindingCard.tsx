import type { Finding } from "@/lib/types";

const SEVERITY_STYLES: Record<string, string> = {
  critical: "border-red-500 bg-red-950/30",
  high: "border-orange-500 bg-orange-950/30",
  medium: "border-yellow-500 bg-yellow-950/30",
  low: "border-blue-500 bg-blue-950/30",
  info: "border-gray-500 bg-gray-800/30",
};

const SEVERITY_BADGE: Record<string, string> = {
  critical: "bg-red-600 text-white",
  high: "bg-orange-600 text-white",
  medium: "bg-yellow-600 text-black",
  low: "bg-blue-600 text-white",
  info: "bg-gray-600 text-white",
};

const CATEGORY_ICONS: Record<string, string> = {
  bug: "🐛",
  security: "🔒",
  style: "✨",
};

interface Props {
  finding: Finding;
}

export default function FindingCard({ finding }: Props) {
  return (
    <div className={`border rounded-lg p-3 ${SEVERITY_STYLES[finding.severity] || SEVERITY_STYLES.info}`}>
      <div className="flex items-start justify-between gap-2 mb-1">
        <div className="flex items-center gap-1">
          <span>{CATEGORY_ICONS[finding.category] || "📝"}</span>
          <span className="font-semibold text-white text-sm">{finding.title}</span>
        </div>
        <span className={`text-xs px-2 py-0.5 rounded-full font-medium flex-shrink-0 ${SEVERITY_BADGE[finding.severity]}`}>
          {finding.severity}
        </span>
      </div>
      <p className="text-xs text-gray-400 mb-1 font-mono">
        {finding.file_path}
        {finding.line_range ? ` :${finding.line_range[0]}-${finding.line_range[1]}` : ""}
      </p>
      <p className="text-sm text-gray-300 mb-2">{finding.description}</p>
      <p className="text-xs text-green-400">💡 {finding.suggestion}</p>
      {finding.code_snippet && (
        <pre className="mt-2 text-xs bg-black/40 rounded p-2 overflow-x-auto text-gray-300">
          {finding.code_snippet}
        </pre>
      )}
    </div>
  );
}
