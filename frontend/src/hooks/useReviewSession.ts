import { useState, useCallback } from "react";
import { startReview } from "@/lib/api";
import { useSSEStream } from "./useSSEStream";
import type { TraceEvent, ReviewResult, Finding, ReviewSummary } from "@/lib/types";

export type ReviewPhase = "idle" | "submitting" | "streaming" | "complete" | "error";

export function useReviewSession() {
  const [phase, setPhase] = useState<ReviewPhase>("idle");
  const [events, setEvents] = useState<TraceEvent[]>([]);
  const [result, setResult] = useState<ReviewResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const { connect, disconnect } = useSSEStream();

  const submit = useCallback(async (prUrl: string) => {
    setPhase("submitting");
    setEvents([]);
    setResult(null);
    setError(null);

    try {
      const { review_id } = await startReview(prUrl);
      setPhase("streaming");

      connect(
        review_id,
        (event: TraceEvent) => {
          setEvents((prev) => [...prev, event]);

          if (event.event_type === "REVIEW_COMPLETE" && event.data) {
            const data = event.data as {
              comment_url: string | null;
              summary: ReviewSummary | null;
              findings: Finding[];
            };
            setResult({
              review_id,
              pr_url: prUrl,
              pr_metadata: null,
              findings: data.findings || [],
              summary: data.summary || null,
              github_comment_url: data.comment_url || null,
              status: "complete",
              error: null,
            });
          }
        },
        () => setPhase("complete"),
        (err: string) => {
          setError(err);
          setPhase("error");
        }
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start review");
      setPhase("error");
    }
  }, [connect]);

  const reset = useCallback(() => {
    disconnect();
    setPhase("idle");
    setEvents([]);
    setResult(null);
    setError(null);
  }, [disconnect]);

  return { phase, events, result, error, submit, reset };
}
