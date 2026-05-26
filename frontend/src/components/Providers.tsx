import { useState, useEffect } from "react";
import { api, Provider, ProviderCreate } from "../api";

const PRESET_URLS: Record<string, string> = {
  openai: "https://api.openai.com/v1",
  anthropic: "https://api.anthropic.com/v1",
  groq: "https://api.groq.com/openai/v1",
  together: "https://api.together.xyz/v1",
  deepseek: "https://api.deepseek.com/v1",
  custom: "",
};

const PRESET_MODELS: Record<string, string[]> = {
  openai: ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo", "o1", "o3-mini"],
  anthropic: ["claude-opus-4-7", "claude-sonnet-4-6", "claude-haiku-4-5-20251001", "claude-3-5-sonnet-20241022"],
  groq: ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768", "gemma2-9b-it"],
  together: ["meta-llama/Llama-3-70b-chat-hf", "mistralai/Mixtral-8x7B-Instruct-v0.1"],
  deepseek: ["deepseek-chat", "deepseek-reasoner"],
  custom: [],
};

export default function Providers() {
  const [providers, setProviders] = useState<Provider[]>([]);
  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState<ProviderCreate>({ name: "", provider_type: "openai", base_url: PRESET_URLS.openai, api_key: "", models: PRESET_MODELS.openai, priority: 100 });
  const [error, setError] = useState("");

  const load = () => api.providers.list().then(setProviders);
  useEffect(() => { load(); }, []);

  const selectType = (type: string) => {
    setForm(f => ({ ...f, provider_type: type, base_url: PRESET_URLS[type] || "", models: PRESET_MODELS[type] || [], name: type !== "custom" ? type : f.name }));
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await api.providers.create(form);
      setAdding(false);
      load();
    } catch (err: unknown) { setError(err instanceof Error ? err.message : "Error"); }
  };

  const inputStyle: React.CSSProperties = { width: "100%", padding: "8px 10px", background: "var(--bg)", border: "1px solid var(--border)", borderRadius: 6, color: "var(--text)", marginBottom: 12 };
  const labelStyle: React.CSSProperties = { display: "block", marginBottom: 4, color: "var(--muted)", fontSize: 12 };

  return (
    <div style={{ padding: 32 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 24 }}>
        <div style={{ fontSize: 20, fontWeight: 700 }}>Providers</div>
        <button onClick={() => setAdding(true)} style={{ padding: "8px 16px", background: "var(--accent)", border: "none", borderRadius: 6, color: "#fff", fontWeight: 600, cursor: "pointer" }}>
          + Add provider
        </button>
      </div>

      <div style={{ display: "grid", gap: 12 }}>
        {providers.map(p => (
          <div key={p.id} style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 10, padding: "16px 20px", display: "flex", alignItems: "center", gap: 16 }}>
            <div style={{ width: 8, height: 8, borderRadius: "50%", background: p.is_active ? "var(--green)" : "var(--muted)", flexShrink: 0 }} />
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 600 }}>{p.name}</div>
              <div style={{ color: "var(--muted)", fontSize: 12, marginTop: 2 }}>{p.base_url} · priority {p.priority}</div>
              <div style={{ marginTop: 6, display: "flex", flexWrap: "wrap", gap: 4 }}>
                {p.models.slice(0, 6).map(m => (
                  <span key={m} style={{ background: "var(--bg)", border: "1px solid var(--border)", borderRadius: 4, padding: "2px 7px", fontSize: 11, fontFamily: "monospace" }}>{m}</span>
                ))}
                {p.models.length > 6 && <span style={{ fontSize: 11, color: "var(--muted)" }}>+{p.models.length - 6}</span>}
              </div>
            </div>
            <button onClick={() => api.providers.toggle(p.id).then(load)} style={{ padding: "6px 12px", background: "transparent", border: "1px solid var(--border)", borderRadius: 6, color: "var(--muted)", cursor: "pointer", fontSize: 12 }}>
              {p.is_active ? "Disable" : "Enable"}
            </button>
            <button onClick={() => api.providers.delete(p.id).then(load)} style={{ padding: "6px 12px", background: "transparent", border: "1px solid #450a0a", borderRadius: 6, color: "var(--red)", cursor: "pointer", fontSize: 12 }}>
              Delete
            </button>
          </div>
        ))}
        {providers.length === 0 && <div style={{ color: "var(--muted)", padding: 24, textAlign: "center" }}>No providers. Add one to start routing requests.</div>}
      </div>

      {adding && (
        <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.7)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 100 }}>
          <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 12, padding: 32, width: 480 }}>
            <div style={{ fontWeight: 700, fontSize: 16, marginBottom: 20 }}>Add provider</div>
            <form onSubmit={submit}>
              <label style={labelStyle}>Type</label>
              <select value={form.provider_type} onChange={e => selectType(e.target.value)} style={{ ...inputStyle }}>
                {Object.keys(PRESET_URLS).map(t => <option key={t} value={t}>{t}</option>)}
              </select>
              <label style={labelStyle}>Name</label>
              <input style={inputStyle} value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} required />
              <label style={labelStyle}>Base URL</label>
              <input style={inputStyle} value={form.base_url} onChange={e => setForm(f => ({ ...f, base_url: e.target.value }))} required />
              <label style={labelStyle}>API Key</label>
              <input style={inputStyle} type="password" value={form.api_key} onChange={e => setForm(f => ({ ...f, api_key: e.target.value }))} required placeholder="sk-..." />
              <label style={labelStyle}>Priority (lower = first)</label>
              <input style={inputStyle} type="number" value={form.priority} onChange={e => setForm(f => ({ ...f, priority: Number(e.target.value) }))} />
              {error && <div style={{ color: "var(--red)", fontSize: 13, marginBottom: 12 }}>{error}</div>}
              <div style={{ display: "flex", gap: 8, justifyContent: "flex-end" }}>
                <button type="button" onClick={() => setAdding(false)} style={{ padding: "8px 16px", background: "transparent", border: "1px solid var(--border)", borderRadius: 6, color: "var(--text)", cursor: "pointer" }}>Cancel</button>
                <button type="submit" style={{ padding: "8px 16px", background: "var(--accent)", border: "none", borderRadius: 6, color: "#fff", fontWeight: 600, cursor: "pointer" }}>Add</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
