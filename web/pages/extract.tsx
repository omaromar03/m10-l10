import { useRouter } from "next/router";
import { useState } from "react";
import { authFetch } from "../lib/api";
import type { ExtractResponse } from "../lib/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function formatDetail(detail: unknown): string {
  if (typeof detail === "string") return detail;
  return JSON.stringify(detail);
}

export default function ExtractPage() {
  const router = useRouter();
  const [text, setText] = useState("");
  const [result, setResult] = useState<ExtractResponse | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit() {
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await authFetch(`${API_URL}/extract`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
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
      <h1>Extract - Named Entity Recognition</h1>
      <textarea
        rows={8}
        value={text}
        onChange={(event) => setText(event.target.value)}
        placeholder="Paste recipe text..."
      />
      <button onClick={submit} disabled={!text || loading}>
        {loading ? "Extracting..." : "Extract"}
      </button>

      {error && <p role="alert">{error}</p>}

      {result && (
        <section>
          <h2>Entities</h2>
          {result.entities.length === 0 ? (
            <p>No entities found.</p>
          ) : (
            <ul>
              {result.entities.map((entity) => (
                <li key={`${entity.start}-${entity.end}-${entity.label}`}>
                  <span className="entity-span" data-testid="entity-span">
                    {entity.text}
                  </span>{" "}
                  <strong>{entity.label}</strong> {entity.start}-{entity.end}
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </main>
  );
}
