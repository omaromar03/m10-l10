import { useRouter } from "next/router";
import { useMemo, useState } from "react";
import { authFetch } from "../lib/api";
import type { KGResponse } from "../lib/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function formatDetail(detail: unknown): string {
  if (typeof detail === "string") return detail;
  return JSON.stringify(detail);
}

export default function KgPage() {
  const router = useRouter();
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<KGResponse | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const columns = useMemo(() => {
    if (!result || result.rows.length === 0) return [];
    return Object.keys(result.rows[0]);
  }, [result]);

  async function submit() {
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await authFetch(`${API_URL}/kg/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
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
      <h1>Knowledge Graph - Recipe Query</h1>
      <input
        value={question}
        onChange={(event) => setQuestion(event.target.value)}
        placeholder="e.g. Find Sichuan recipes"
      />
      <button onClick={submit} disabled={!question || loading}>
        {loading ? "Asking..." : "Ask"}
      </button>

      {error && <p role="alert">{error}</p>}

      {result && (
        <section>
          <h2>Cypher</h2>
          <pre>{result.cypher}</pre>

          <h2>Rows ({result.count})</h2>
          {result.rows.length === 0 ? (
            <p>No rows returned.</p>
          ) : (
            <table>
              <thead>
                <tr>
                  {columns.map((column) => (
                    <th key={column}>{column}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.rows.map((row, index) => (
                  <tr key={index} data-testid="kg-row">
                    {columns.map((column) => (
                      <td key={column}>{String(row[column] ?? "")}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      )}
    </main>
  );
}
