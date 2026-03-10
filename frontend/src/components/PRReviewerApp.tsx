"use client";
import { useReviewSession } from "@/hooks/useReviewSession";
import PRInputForm from "./PRInputForm";
import AgentTracePanel from "./AgentTracePanel";
import ReviewResultPanel from "./ReviewResultPanel";

export default function PRReviewerApp() {
  const { phase, events, result, error, submit, reset } = useReviewSession();
  const isActive = phase === "submitting" || phase === "streaming";
  const isComplete = phase === "complete" || phase === "error";

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 flex flex-col">
      {/* Header */}
      <header className="border-b border-gray-800 px-6 py-4">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-white">PR Reviewer</h1>
            <p className="text-sm text-gray-400">AI-powered code review with parallel agents</p>
          </div>
          {isComplete && (
            <button
              onClick={reset}
              className="px-4 py-2 text-sm text-gray-400 hover:text-white border border-gray-600 hover:border-gray-400 rounded-lg transition-colors"
            >
              New Review
            </button>
          )}
        </div>
      </header>

      {/* Input */}
      <div className="border-b border-gray-800 px-6 py-4">
        <div className="max-w-7xl mx-auto">
          <PRInputForm onSubmit={submit} disabled={isActive} />
          {error && (
            <p className="mt-2 text-sm text-red-400">Error: {error}</p>
          )}
        </div>
      </div>

      {/* Main content */}
      <div className="flex-1 px-6 py-4 overflow-hidden">
        <div className="max-w-7xl mx-auto h-full grid grid-cols-2 gap-4" style={{ height: "calc(100vh - 200px)" }}>
          <AgentTracePanel events={events} isStreaming={phase === "streaming"} />
          <ReviewResultPanel result={result} isComplete={isComplete} />
        </div>
      </div>
    </div>
  );
}
