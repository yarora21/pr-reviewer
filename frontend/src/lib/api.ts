export async function startReview(prUrl: string): Promise<{ review_id: string }> {
  const response = await fetch("/api/review", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ pr_url: prUrl }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  return response.json();
}

export async function getReview(reviewId: string) {
  const response = await fetch(`/api/review/${reviewId}`);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}
