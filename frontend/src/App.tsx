import { useState, useEffect } from "react";
import { api, setToken, hasToken } from "./api";
import Overview from "./components/Overview";
import RequestLog from "./components/RequestLog";
import Providers from "./components/Providers";
import Keys from "./components/Keys";
import Projects from "./components/Projects";

type Page = "overview" | "requests" | "providers" | "keys" | "projects";

const NAV: { id: Page; label: string }[] = [
  { id: "overview", label: "Overview" },
  { id: "requests", label: "Requests" },
  { id: "providers", label: "Providers" },
  { id: "keys", label: "API Keys" },
  { id: "projects", label: "Projects" },
];

const navBtn = (active: boolean): React.CSSProperties => ({
  display: "block", width: "100%", textAlign: "left",
  padding: "9px 20px", border: "none", background: active ? "var(--border)" : "transparent",
  color: active ? "var(--text)" : "var(--muted)", cursor: "pointer",
  borderLeft: active ? "2px solid var(--accent)" : "2px solid transparent",
  transition: "all 0.15s",
});

const s: Record<string, React.CSSProperties> = {
  layout: { display: "flex", minHeight: "100vh" },
  sidebar: { width: 200, background: "var(--surface)", borderRight: "1px solid var(--border)", display: "flex", flexDirection: "column", padding: "24px 0" },
  logo: { padding: "0 20px 24px", fontSize: 18, fontWeight: 700, letterSpacing: -0.5 },
  logoAccent: { color: "var(--accent)" },
  main: { flex: 1, overflow: "auto" },
  authWrap: { display: "flex", alignItems: "center", justifyContent: "center", minHeight: "100vh", background: "var(--bg)" },
  authBox: { background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 12, padding: 40, width: 360 },
  authTitle: { fontSize: 22, fontWeight: 700, marginBottom: 6 },
  authSub: { color: "var(--muted)", marginBottom: 28, fontSize: 13 },
  label: { display: "block", marginBottom: 6, color: "var(--muted)", fontSize: 12, textTransform: "uppercase", letterSpacing: 0.5 },
  input: { width: "100%", padding: "9px 12px", background: "var(--bg)", border: "1px solid var(--border)", borderRadius: 6, color: "var(--text)", marginBottom: 16 },
  btn: { width: "100%", padding: "10px", background: "var(--accent)", border: "none", borderRadius: 6, color: "#fff", fontWeight: 600, cursor: "pointer" },
  toggleLink: { textAlign: "center" as const, marginTop: 16, color: "var(--muted)", fontSize: 13 },
};

function AuthScreen({ onAuth }: { onAuth: () => void }) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const res = mode === "login"
        ? await api.login(email, password)
        : await api.register(email, password);
      setToken(res.access_token);
      onAuth();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Error");
    }
  };

  return (
    <div style={s.authWrap}>
      <div style={s.authBox}>
        <div style={s.authTitle}>
          <span style={{ color: "var(--accent)" }}>⬡</span> Helix
        </div>
        <div style={s.authSub}>AI API Gateway — {mode === "login" ? "Sign in" : "Create account"}</div>
        <form onSubmit={submit}>
          <label style={s.label}>Email</label>
          <input style={s.input} type="email" value={email} onChange={e => setEmail(e.target.value)} required autoFocus />
          <label style={s.label}>Password</label>
          <input style={s.input} type="password" value={password} onChange={e => setPassword(e.target.value)} required />
          {error && <div style={{ color: "var(--red)", fontSize: 13, marginBottom: 12 }}>{error}</div>}
          <button style={s.btn} type="submit">{mode === "login" ? "Sign in" : "Create account"}</button>
        </form>
        <div style={s.toggleLink}>
          {mode === "login" ? (
            <>No account? <span style={{ color: "var(--accent)", cursor: "pointer" }} onClick={() => setMode("register")}>Register</span></>
          ) : (
            <>Have account? <span style={{ color: "var(--accent)", cursor: "pointer" }} onClick={() => setMode("login")}>Sign in</span></>
          )}
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const [authed, setAuthed] = useState(hasToken());
  const [page, setPage] = useState<Page>("overview");

  useEffect(() => {
    if (authed) api.me().catch(() => setAuthed(false));
  }, [authed]);

  if (!authed) return <AuthScreen onAuth={() => setAuthed(true)} />;

  return (
    <div style={s.layout}>
      <nav style={s.sidebar}>
        <div style={s.logo}><span style={s.logoAccent}>⬡</span> Helix</div>
        {NAV.map(n => (
          <button key={n.id} style={navBtn(page === n.id)} onClick={() => setPage(n.id)}>
            {n.label}
          </button>
        ))}
        <div style={{ flex: 1 }} />
        <button style={{ ...navBtn(false), color: "var(--red)" }}
          onClick={() => { localStorage.clear(); setAuthed(false); }}>
          Sign out
        </button>
      </nav>
      <main style={s.main}>
        {page === "overview" && <Overview />}
        {page === "requests" && <RequestLog />}
        {page === "providers" && <Providers />}
        {page === "keys" && <Keys />}
        {page === "projects" && <Projects />}
      </main>
    </div>
  );
}
