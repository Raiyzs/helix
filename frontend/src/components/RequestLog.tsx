import { useState, useEffect } from "react";
import { api, RequestEntry } from "../api";

const badge = (status: string, cacheHit: boolean): React.CSSProperties => ({
  display: "inline-block", padding: "2px 8px", borderRadius: 4, fontSize: 11, fontWeight: 600,
  background: cacheHit ? "#064e3b" : status === "success" ? "#1e3a5f" : "#450a0a",
  color: cacheHit ? "#10b981" : status === "success" ? "#60a5fa" : "#ef4444",
});

export default function RequestLog() {
  const [rows, setRows] = useState<RequestEntry[]>([]);
  const [offset, setOffset] = useState(0);

  const load = (off = 0) => {
    api.metrics.requests(50, off).then(r => {
      setRows(off === 0 ? r : prev => [...prev, ...r]);
      setOffset(off + r.length);
    });
  };

  useEffect(() => { load(0); }, []);

  return (
    <div style={{ padding: 32 }}>
      <div style={{ fontSize: 20, fontWeight: 700, marginBottom: 24 }}>Request Log</div>
      <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 10, overflow: "hidden" }}>
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr>
              {["Status", "Model", "→ Used", "Tokens", "Cost", "Latency", "Time"].map(h => (
                <th key={h} style={{ textAlign: "left", color: "var(--muted)", fontSize: 11, textTransform: "uppercase", padding: "12px 16px", borderBottom: "1px solid var(--border)", fontWeight: 600 }}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(r => (
              <tr key={r.id} style={{ borderBottom: "1px solid var(--border)" }}>
                <td style={{ padding: "10px 16px" }}>
                  <span style={badge(r.status, r.cache_hit)}>
                    {r.cache_hit ? "cached" : r.status}
                  </span>
                </td>
                <td style={{ padding: "10px 16px", fontFamily: "monospace", fontSize: 12 }}>{r.model_requested}</td>
                <td style={{ padding: "10px 16px", fontFamily: "monospace", fontSize: 12, color: "var(--muted)" }}>{r.model_used || "—"}</td>
                <td style={{ padding: "10px 16px", color: "var(--muted)", fontSize: 12 }}>
                  {r.prompt_tokens + r.completion_tokens > 0
                    ? `${r.prompt_tokens} + ${r.completion_tokens}`
                    : "—"}
                </td>
                <td style={{ padding: "10px 16px", fontSize: 12 }}>
                  {r.cost_usd > 0 ? `$${r.cost_usd.toFixed(6)}` : "—"}
                </td>
                <td style={{ padding: "10px 16px", fontSize: 12, color: r.latency_ms > 3000 ? "var(--yellow)" : "inherit" }}>
                  {r.latency_ms != null ? `${r.latency_ms}ms` : "—"}
                </td>
                <td style={{ padding: "10px 16px", color: "var(--muted)", fontSize: 12 }}>
                  {r.created_at ? new Date(r.created_at).toLocaleString() : "—"}
                </td>
              </tr>
            ))}
            {rows.length === 0 && (
              <tr>
                <td colSpan={7} style={{ padding: 32, textAlign: "center", color: "var(--muted)" }}>
                  No requests yet. Send one through your API key to see it here.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      {rows.length >= 50 && (
        <button
          onClick={() => load(offset)}
          style={{ marginTop: 16, padding: "8px 20px", background: "var(--surface)", border: "1px solid var(--border)", color: "var(--text)", borderRadius: 6, cursor: "pointer" }}
        >
          Load more
        </button>
      )}
    </div>
  );
}
