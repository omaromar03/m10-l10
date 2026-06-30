import { useRouter } from "next/router";
import { useState } from "react";
import { authFetch } from "../lib/api";
import type { RAGResponse } from "../lib/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const CITATION_PATTERN = /(\[\d+\])/g;

function formatDetail(detail: unknown): string {
  if (typeof detail === "string") return detail;
  return JSON.stringify(detail);
}

function renderAnswer(answer: string) {
  return answer.split(CITATION_PATTERN).map((part, index) => {
    if (/^\[\d+\]$/.test(part)) {
      return (
        <span className="citation-marker" data-testid="citation-marker" key={`${part}-${index}`}>
          {part}
        </span>
      );
    }
    return <span key={index}>{part}</span>;
  });
}

export default function RagPage() {
  const router = useRouter();
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<RAGResponse | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit() {
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await authFetch(`${API_URL}/rag/answer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, k: 4 }),
      });

      if (response.status === 401) {
        router.push("/login");
        return;
      }
      if (response.status === 403) {
        setError("Insufficient scope.");
        return;
      }
      if (response.status === 503) {
        setError("The backend is starting up - please try again in a moment.");
        return;
      }

      const body = await response.json();
      if (!response.ok) {
        setError(formatDetail(body.detail));
        return;
      }

      setResult(body);
    } catch {
      setError("Could not reach the backend.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main>
      <h1>RAG - Cited Answer</h1>
      <input
        value={question}
        onChange={(event) => setQuestion(event.target.value)}
        placeholder="Ask a recipe question..."
      />
      <button onClick={submit} disabled={!question || loading}>
        {loading ? "Asking..." : "Ask"}
      </button>

      {error && <p role="alert">{error}</p>}

      {result && (
        <section>
          <h2>Answer</h2>
          <p>{renderAnswer(result.answer)}</p>

          <h2>Citations</h2>
          {result.citations.length === 0 ? (
            <p>No grounded citations returned.</p>
          ) : (
            <ul>
              {result.citations.map((citation) => (
                <li key={citation.chunk_id}>
                  chunk {citation.chunk_id} - score {citation.score.toFixed(2)}
                </li>
              ))}
            </ul>
          )}

          <p>Confidence: {result.confidence.toFixed(2)}</p>
        </section>
      )}
    </main>
  );
}
