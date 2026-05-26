import { useState, useEffect } from "react";
import { api, ApiKey, Project } from "../api";

export default function Keys() {
  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [adding, setAdding] = useState(false);
  const [newKey, setNewKey] = useState<string | null>(null);
  const [form, setForm] = useState({ name: "", project_id: "", rate_limit_rpm: 60 });

  const load = () => Promise.all([api.keys.list(), api.projects.list()]).then(([k, p]) => { setKeys(k); setProjects(p); });
  useEffect(() => { load(); }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await api.keys.create(form);
    if (res.full_key) setNewKey(res.full_key);
    setAdding(false);
    load();
  };

  const inputStyle: React.CSSProperties = { width: "100%", padding: "8px 10px", background: "var(--bg)", border: "1px solid var(--border)", borderRadius: 6, color: "var(--text)", marginBottom: 12 };
  const labelStyle: React.CSSProperties = { display: "block", marginBottom: 4, color: "var(--muted)", fontSize: 12 };

  return (
    <div style={{ padding: 32 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 24 }}>
        <div style={{ fontSize: 20, fontWeight: 700 }}>API Keys</div>
        <button onClick={() => setAdding(true)} style={{ padding: "8px 16px", background: "var(--accent)", border: "none", borderRadius: 6, color: "#fff", fontWeight: 600, cursor: "pointer" }}>
          + New key
        </button>
      </div>

      {newKey && (
        <div style={{ background: "#064e3b", border: "1px solid #065f46", borderRadius: 8, padding: 16, marginBottom: 24 }}>
          <div style={{ fontWeight: 600, color: "#10b981", marginBottom: 6 }}>Key created — copy it now, it won't be shown again</div>
          <code style={{ fontFamily: "monospace", fontSize: 13, wordBreak: "break-all" }}>{newKey}</code>
          <button onClick={() => { navigator.clipboard.writeText(newKey); setNewKey(null); }}
            style={{ display: "block", marginTop: 10, padding: "6px 14px", background: "#10b981", border: "none", borderRadius: 5, color: "#fff", cursor: "pointer", fontSize: 12 }}>
            Copy & dismiss
          </button>
        </div>
      )}

      <div style={{ display: "grid", gap: 10 }}>
        {keys.map(k => (
          <div key={k.id} style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 10, padding: "14px 20px", display: "flex", alignItems: "center", gap: 16 }}>
            <div style={{ width: 8, height: 8, borderRadius: "50%", background: k.is_active ? "var(--green)" : "var(--muted)", flexShrink: 0 }} />
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 600 }}>{k.name}</div>
              <code style={{ color: "var(--muted)", fontSize: 12, fontFamily: "monospace" }}>{k.key_prefix}...</code>
              <span style={{ color: "var(--muted)", fontSize: 12, marginLeft: 12 }}>{k.rate_limit_rpm} rpm</span>
            </div>
            <button onClick={() => api.keys.revoke(k.id).then(load)} style={{ padding: "6px 12px", background: "transparent", border: "1px solid #450a0a", borderRadius: 6, color: "var(--red)", cursor: "pointer", fontSize: 12 }}>
              Revoke
            </button>
          </div>
        ))}
        {keys.length === 0 && <div style={{ color: "var(--muted)", padding: 24, textAlign: "center" }}>No keys. Create one to start using the gateway.</div>}
      </div>

      {adding && (
        <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.7)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 100 }}>
          <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 12, padding: 32, width: 400 }}>
            <div style={{ fontWeight: 700, fontSize: 16, marginBottom: 20 }}>New API key</div>
            <form onSubmit={submit}>
              <label style={labelStyle}>Name</label>
              <input style={inputStyle} value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} placeholder="e.g. production" required />
              <label style={labelStyle}>Project</label>
              <select style={inputStyle} value={form.project_id} onChange={e => setForm(f => ({ ...f, project_id: e.target.value }))} required>
                <option value="">Select project…</option>
                {projects.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
              <label style={labelStyle}>Rate limit (req/min)</label>
              <input style={inputStyle} type="number" value={form.rate_limit_rpm} onChange={e => setForm(f => ({ ...f, rate_limit_rpm: Number(e.target.value) }))} />
              <div style={{ display: "flex", gap: 8, justifyContent: "flex-end" }}>
                <button type="button" onClick={() => setAdding(false)} style={{ padding: "8px 16px", background: "transparent", border: "1px solid var(--border)", borderRadius: 6, color: "var(--text)", cursor: "pointer" }}>Cancel</button>
                <button type="submit" style={{ padding: "8px 16px", background: "var(--accent)", border: "none", borderRadius: 6, color: "#fff", fontWeight: 600, cursor: "pointer" }}>Create</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
