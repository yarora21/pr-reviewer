import type { TraceEvent as TraceEventType } from "@/lib/types";

const EVENT_ICONS: Record<string, string> = {
  FETCHING_PR: "🔍",
  PR_FETCHED: "✅",
  CHUNKING_DIFF: "✂️",
  DIFF_CHUNKED: "✅",
  AGENT_STARTED: "🚀",
  AGENT_THINKING: "🤔",
  AGENT_COMPLETE: "✅",
  SYNTHESIZING: "🔄",
  POSTING_COMMENT: "💬",
  REVIEW_COMPLETE: "🎉",
  ERROR: "❌",
};

const AGENT_COLORS: Record<string, string> = {
  bugs: "text-red-400",
  security: "text-orange-400",
  style: "text-blue-400",
  orchestrator: "text-gray-400",
};

interface Props {
  event: TraceEventType;
}

export default function TraceEventComponent({ event }: Props) {
  const icon = EVENT_ICONS[event.event_type] || "📌";
  const agentColor = event.agent ? AGENT_COLORS[event.agent] || "text-gray-400" : "text-gray-400";
  const time = new Date(event.timestamp).toLocaleTimeString();

  return (
    <div className="flex items-start gap-2 py-1 text-sm">
      <span className="text-base leading-5 flex-shrink-0">{icon}</span>
      <div className="flex-1 min-w-0">
        <span className={`font-medium ${agentColor} mr-1`}>
          {event.agent ? `[${event.agent}]` : ""}
        </span>
        <span className="text-gray-200">{event.message}</span>
      </div>
      <span className="text-gray-500 text-xs flex-shrink-0">{time}</span>
    </div>
  );
}
