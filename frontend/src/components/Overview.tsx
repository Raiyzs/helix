import { useState, useEffect } from "react";
import { api, Overview as OvType, TimeseriesPoint, ModelStat } from "../api";
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, BarChart, Bar, Cell } from "recharts";

const s: Record<string, React.CSSProperties> = {
  page: { padding: 32 },
  title: { fontSize: 20, fontWeight: 700, marginBottom: 24 },
  grid: { display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16, marginBottom: 32 },
  card: { background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 10, padding: "20px 24px" },
  cardLabel: { color: "var(--muted)", fontSize: 12, textTransform: "uppercase" as const, letterSpacing: 0.5, marginBottom: 8 },
  cardValue: { fontSize: 28, fontWeight: 700 },
  cardSub: { color: "var(--muted)", fontSize: 12, marginTop: 4 },
  row: { display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 },
  chartCard: { background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 10, padding: 24 },
  chartTitle: { fontWeight: 600, marginBottom: 16 },
  table: { width: "100%", borderCollapse: "collapse" as const },
  th: { textAlign: "left" as const, color: "var(--muted)", fontSize: 12, textTransform: "uppercase" as const, padding: "8px 0", borderBottom: "1px solid var(--border)" },
  td: { padding: "10px 0", borderBottom: "1px solid var(--border)", fontSize: 13 },
};

function StatCard({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div style={s.card}>
      <div style={s.cardLabel}>{label}</div>
      <div style={s.cardValue}>{value}</div>
      {sub && <div style={s.cardSub}>{sub}</div>}
    </div>
  );
}

export default function Overview() {
  const [ov, setOv] = useState<OvType | null>(null);
  const [ts, setTs] = useState<TimeseriesPoint[]>([]);
  const [models, setModels] = useState<ModelStat[]>([]);
  const [days, setDays] = useState(7);

  useEffect(() => {
    api.metrics.overview(30).then(setOv);
    api.metrics.timeseries(days).then(setTs);
    api.metrics.models(30).then(setModels);
  }, [days]);

  const COLORS = ["#7c3aed", "#06b6d4", "#10b981", "#f59e0b", "#ef4444"];

  return (
    <div style={s.page}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 24 }}>
        <div style={s.title}>Overview</div>
        <select
          value={days}
          onChange={e => setDays(Number(e.target.value))}
          style={{ background: "var(--surface)", border: "1px solid var(--border)", color: "var(--text)", padding: "6px 10px", borderRadius: 6 }}
        >
          <option value={1}>24h</option>
          <option value={7}>7 days</option>
          <option value={30}>30 days</option>
        </select>
      </div>

      <div style={s.grid}>
        <StatCard label="Total Requests" value={ov ? ov.total_requests.toLocaleString() : "—"} />
        <StatCard label="Total Cost" value={ov ? `$${ov.total_cost_usd.toFixed(4)}` : "—"} sub="USD" />
        <StatCard label="Cache Hit Rate" value={ov ? `${ov.cache_hit_rate.toFixed(1)}%` : "—"} sub="semantic cache" />
        <StatCard label="Avg Latency" value={ov ? `${Math.round(ov.avg_latency_ms)}ms` : "—"} />
      </div>

      <div style={s.row}>
        <div style={s.chartCard}>
          <div style={s.chartTitle}>Requests / day</div>
          <ResponsiveContainer width="100%" height={200}>
            <AreaChart data={ts}>
              <defs>
                <linearGradient id="reqGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#7c3aed" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#7c3aed" stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="date" tick={{ fill: "var(--muted)", fontSize: 11 }} tickLine={false} axisLine={false} />
              <YAxis tick={{ fill: "var(--muted)", fontSize: 11 }} tickLine={false} axisLine={false} />
              <Tooltip contentStyle={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 6 }} />
              <Area type="monotone" dataKey="requests" stroke="#7c3aed" fill="url(#reqGrad)" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div style={s.chartCard}>
          <div style={s.chartTitle}>Cost by model</div>
          {models.length === 0 ? (
            <div style={{ color: "var(--muted)", fontSize: 13, marginTop: 24 }}>No data yet</div>
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={models.slice(0, 5)} layout="vertical">
                <XAxis type="number" tick={{ fill: "var(--muted)", fontSize: 11 }} tickLine={false} axisLine={false} />
                <YAxis dataKey="model" type="category" width={140} tick={{ fill: "var(--muted)", fontSize: 11 }} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 6 }}
                  formatter={(v: number) => [`$${v.toFixed(6)}`, "Cost"]}
                />
                <Bar dataKey="cost_usd" radius={[0, 4, 4, 0]}>
                  {models.slice(0, 5).map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>
    </div>
  );
}
