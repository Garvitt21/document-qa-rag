import { useEffect, useRef, useState } from "react";
import { ask, deleteDoc, listDocs, uploadDoc } from "./api.js";

function Sidebar({ docs, refresh }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function onPick(e) {
    const file = e.target.files[0];
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      await uploadDoc(file);
      await refresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
      e.target.value = "";
    }
  }

  async function onDelete(name) {
    await deleteDoc(name);
    refresh();
  }

  return (
    <aside className="sidebar">
      <h2>Your documents</h2>
      <label className="upload">
        {busy ? "Indexing…" : "+ Upload PDF"}
        <input type="file" accept="application/pdf" onChange={onPick} disabled={busy} hidden />
      </label>
      {error && <p className="error">{error}</p>}
      <ul>
        {docs.map((d) => (
          <li key={d.name}>
            <span title={d.name}>{d.name}</span>
            <small>{d.pages} pp</small>
            <button onClick={() => onDelete(d.name)} aria-label={`Remove ${d.name}`}>×</button>
          </li>
        ))}
      </ul>
      {docs.length === 0 && <p className="hint">Upload a PDF to get started.</p>}
    </aside>
  );
}

function Message({ m }) {
  return (
    <div className={`msg ${m.role} ${m.found === false ? "notfound" : ""}`}>
      <p>{m.text}</p>
      {m.sources?.length > 0 && (
        <details>
          <summary>Sources ({m.sources.length})</summary>
          {m.sources.map((s, i) => (
            <div className="source" key={i}>
              <strong>{s.doc} · p.{s.page}</strong>
              <span>{s.snippet}…</span>
            </div>
          ))}
        </details>
      )}
    </div>
  );
}

export default function App() {
  const [docs, setDocs] = useState([]);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottom = useRef(null);

  const refresh = () => listDocs().then(setDocs).catch(() => {});
  useEffect(() => { refresh(); }, []);
  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth" }); }, [messages]);

  async function send(e) {
    e.preventDefault();
    const q = input.trim();
    if (!q || loading) return;
    setInput("");
    setMessages((m) => [...m, { role: "user", text: q }]);
    setLoading(true);
    try {
      const res = await ask(q);
      setMessages((m) => [...m, { role: "bot", text: res.answer, found: res.found, sources: res.sources }]);
    } catch (err) {
      setMessages((m) => [...m, { role: "bot", text: `Something went wrong: ${err.message}`, found: false }]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="layout">
      <Sidebar docs={docs} refresh={refresh} />
      <main className="chat">
        <div className="messages">
          {messages.length === 0 && <p className="hint">Ask something about your documents.</p>}
          {messages.map((m, i) => <Message key={i} m={m} />)}
          {loading && <div className="msg bot"><p>Thinking…</p></div>}
          <div ref={bottom} />
        </div>
        <form onSubmit={send}>
          <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask a question…" />
          <button disabled={loading || !input.trim()}>Send</button>
        </form>
      </main>
    </div>
  );
}
