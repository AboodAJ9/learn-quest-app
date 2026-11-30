"use client";
import { useState } from "react";

const API = "http://localhost:8000";
type Msg = { role: "bot" | "user"; text: string };

export default function Home() {
  const [docId, setDocId] = useState<string>();
  const [sid, setSid] = useState<string>();
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const add = (m: Msg) => setMsgs((prev) => [...prev, m]);

  async function upload(file: File) {
    setLoading(true);
    const fd = new FormData(); fd.append("file", file);
    const res = await fetch(`${API}/documents`, { method: "POST", body: fd }).then((r) => r.json());
    setDocId(res.document_id); setLoading(false);
    add({ role: "bot", text: `„${file.name}“ ist verarbeitet. Bereit für das Quiz?` });
  }

  async function start() {
    setLoading(true);
    const res = await fetch(`${API}/quiz`, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ document_id: docId, total: 5 }) }).then((r) => r.json());
    setSid(res.session_id); setLoading(false);
    add({ role: "bot", text: `Frage ${res.nr}/${res.total}: ${res.question}` });
  }

  async function send() {
    if (!input.trim() || !sid) return;
    add({ role: "user", text: input }); setInput(""); setLoading(true);
    const res = await fetch(`${API}/quiz/${sid}/answer`, { method: "POST",
      headers: { "Content-Type": "application/json" }, body: JSON.stringify({ answer: input }) }).then((r) => r.json());
    const src = res.sources.map((s: any) => `${s.file} S. ${s.page}`).join(", ");
    add({ role: "bot", text: `${res.grading.verdict.toUpperCase()}: ${res.grading.feedback}\n\nMusterlösung: ${res.grading.model_answer}\nQuellen: ${src}` });
    if (res.next) add({ role: "bot", text: `Frage ${res.next.nr}/${res.next.total}: ${res.next.question}` });
    if (res.summary) { add({ role: "bot", text: `Fertig! ${res.summary.score}/${res.summary.total} Punkte.` }); setSid(undefined); }
    setLoading(false);
  }

  return (
    <main className="mx-auto max-w-2xl p-6 space-y-4">
      <h1 className="text-2xl font-bold">Lern-Chatbot</h1>
      <input type="file" accept=".pdf" onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])} />
      {docId && !sid && <button onClick={start} className="rounded bg-black px-4 py-2 text-white">Quiz starten</button>}
      <div className="space-y-3">
        {msgs.map((m, i) => (
          <div key={i} className={`whitespace-pre-wrap rounded p-3 ${m.role === "bot" ? "bg-gray-100 text-black" : "bg-blue-600 text-white ml-12"}`}>{m.text}</div>
        ))}
        {loading && <div className="text-gray-500">…denkt nach</div>}
      </div>
      {sid && (
        <div className="flex gap-2">
          <textarea value={input} onChange={(e) => setInput(e.target.value)} className="flex-1 rounded border p-2" rows={3} />
          <button onClick={send} disabled={loading} className="rounded bg-black px-4 text-white">Senden</button>
        </div>
      )}
    </main>
  );
}