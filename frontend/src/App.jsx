import { useState } from "react";

const API = "http://localhost:8000";

export default function App() {
  const [doc, setDoc] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");

  const [messages, setMessages] = useState([]); // {role, text, sources}
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [threadId] = useState(() => crypto.randomUUID());

  async function handleUpload(e) {
    const file = e.target.files[0];
    if (!file) return;
    setUploading(true);
    setError("");
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API}/documents`, { method: "POST", body: form });
      if (!res.ok) throw new Error((await res.json()).detail || "Upload failed");
      setDoc(await res.json());
      setMessages([]);
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  }

  async function handleAsk() {
    if (!question.trim() || !doc) return;
    const q = question;
    setQuestion("");
    setMessages((m) => [...m, { role: "user", text: q }]);
    setAsking(true);
    try {
      const res = await fetch(`${API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          document_id: doc.document_id,
          question: q,
          thread_id: threadId,
        }),
      });
      if (!res.ok) throw new Error("Chat request failed");
      const data = await res.json();
      setMessages((m) => [
        ...m,
        { role: "bot", text: data.answer, sources: data.sources },
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setAsking(false);
    }
  }

  return (
    <div style={{ maxWidth: 700, margin: "0 auto", padding: 20, textAlign: "left" }}>
      <h1>Document Assistant</h1>
      <input type="file" accept=".pdf" onChange={handleUpload} disabled={uploading} />
      {uploading && <p>Uploading and processing...</p>}
      {error && <p style={{ color: "red" }}>{error}</p>}
      {doc && <p>Ready: {doc.filename} ({doc.chunks} chunks)</p>}

      {doc && (
        <div style={{ marginTop: 20 }}>
          {messages.map((m, i) => (
            <div key={i} style={{ marginBottom: 14 }}>
              <strong>{m.role === "user" ? "You" : "Assistant"}:</strong>
              <div style={{ whiteSpace: "pre-wrap" }}>{m.text}</div>
              {m.sources && (
                <details>
                  <summary>Sources ({m.sources.length})</summary>
                  {m.sources.map((s, j) => (
                    <p key={j} style={{ fontSize: 13, margin: "6px 0" }}>
                      <em>{s.filename}, page {s.page}:</em> {s.snippet}...
                    </p>
                  ))}
                </details>
              )}
            </div>
          ))}
          {asking && <p>Thinking...</p>}
          <input
            style={{ width: "75%", padding: 8 }}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleAsk()}
            placeholder="Ask a question about the document"
          />
          <button onClick={handleAsk} disabled={asking} style={{ padding: 8, marginLeft: 8 }}>
            Ask
          </button>
        </div>
      )}
    </div>
  );
}