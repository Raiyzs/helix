import { useState, useEffect } from "react";
import { api, Project } from "../api";

export default function Projects() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState({ name: "", description: "" });

  const load = () => api.projects.list().then(setProjects);
  useEffect(() => { load(); }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.projects.create(form.name, form.description || undefined);
    setAdding(false);
    setForm({ name: "", description: "" });
    load();
  };

  const inputStyle: React.CSSProperties = { width: "100%", padding: "8px 10px", background: "var(--bg)", border: "1px solid var(--border)", borderRadius: 6, color: "var(--text)", marginBottom: 12 };
  const labelStyle: React.CSSProperties = { display: "block", marginBottom: 4, color: "var(--muted)", fontSize: 12 };

  return (
    <div style={{ padding: 32 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 24 }}>
        <div style={{ fontSize: 20, fontWeight: 700 }}>Projects</div>
        <button onClick={() => setAdding(true)} style={{ padding: "8px 16px", background: "var(--accent)", border: "none", borderRadius: 6, color: "#fff", fontWeight: 600, cursor: "pointer" }}>
          + New project
        </button>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: 12 }}>
        {projects.map(p => (
          <div key={p.id} style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 10, padding: 20 }}>
            <div style={{ fontWeight: 600, marginBottom: 4 }}>{p.name}</div>
            <div style={{ color: "var(--muted)", fontSize: 13, marginBottom: 12 }}>{p.description || "No description"}</div>
            {p.budget_limit_usd && (
              <div style={{ fontSize: 12, color: "var(--yellow)" }}>Budget: ${p.budget_limit_usd}/mo</div>
            )}
            <button onClick={() => api.projects.delete(p.id).then(load)}
              style={{ marginTop: 12, padding: "5px 12px", background: "transparent", border: "1px solid #450a0a", borderRadius: 5, color: "var(--red)", cursor: "pointer", fontSize: 12 }}>
              Delete
            </button>
          </div>
        ))}
        {projects.length === 0 && (
          <div style={{ color: "var(--muted)", padding: 24 }}>No projects. Create one, then attach API keys to it.</div>
        )}
      </div>

      {adding && (
        <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.7)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 100 }}>
          <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 12, padding: 32, width: 380 }}>
            <div style={{ fontWeight: 700, fontSize: 16, marginBottom: 20 }}>New project</div>
            <form onSubmit={submit}>
              <label style={labelStyle}>Name</label>
              <input style={inputStyle} value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} required autoFocus />
              <label style={labelStyle}>Description</label>
              <input style={inputStyle} value={form.description} onChange={e => setForm(f => ({ ...f, description: e.target.value }))} />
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
