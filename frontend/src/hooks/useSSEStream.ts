import { useCallback, useRef } from "react";
import type { TraceEvent, EventType } from "@/lib/types";

type EventHandler = (event: TraceEvent) => void;

export function useSSEStream() {
  const eventSourceRef = useRef<EventSource | null>(null);

  const connect = useCallback(
    (reviewId: string, onEvent: EventHandler, onComplete: () => void, onError: (err: string) => void) => {
      // Close any existing connection
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }

      const eventSource = new EventSource(`/api/review/${reviewId}/stream`);
      eventSourceRef.current = eventSource;

      const eventTypes: EventType[] = [
        "FETCHING_PR", "PR_FETCHED", "CHUNKING_DIFF", "DIFF_CHUNKED",
        "AGENT_STARTED", "AGENT_THINKING", "AGENT_COMPLETE",
        "SYNTHESIZING", "POSTING_COMMENT", "REVIEW_COMPLETE", "ERROR",
      ];

      eventTypes.forEach((type) => {
        eventSource.addEventListener(type, (e: MessageEvent) => {
          try {
            const data: TraceEvent = JSON.parse(e.data);
            onEvent(data);
            if (type === "REVIEW_COMPLETE" || type === "ERROR") {
              eventSource.close();
              onComplete();
            }
          } catch {
            console.error("Failed to parse SSE event", e.data);
          }
        });
      });

      eventSource.onerror = () => {
        eventSource.close();
        onError("Connection to review stream lost");
      };
    },
    []
  );

  const disconnect = useCallback(() => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
  }, []);

  return { connect, disconnect };
}
