"use client";
import { useEffect, useRef } from "react";
import type { TraceEvent } from "@/lib/types";
import TraceEventComponent from "./TraceEvent";

interface Props {
  events: TraceEvent[];
  isStreaming: boolean;
}

export default function AgentTracePanel({ events, isStreaming }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [events]);

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-lg font-semibold text-white">Agent Trace</h2>
        {isStreaming && (
          <span className="flex items-center gap-1 text-xs text-green-400">
            <span className="w-2 h-2 bg-green-400 rounded-full animate-pulse" />
            Live
          </span>
        )}
      </div>
      <div className="flex-1 overflow-y-auto bg-gray-900 rounded-lg p-3 font-mono space-y-0.5 min-h-0">
        {events.length === 0 ? (
          <p className="text-gray-500 text-sm">Waiting for agent activity...</p>
        ) : (
          events.map((event, i) => (
            <TraceEventComponent key={i} event={event} />
          ))
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
