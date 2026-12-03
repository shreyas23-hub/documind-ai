"use client";
import { useState } from "react";
const API = process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000";
type Match = { judgment_id: string; case_title: string; court: string; court_level: string; decision_date: string; neutral_citation?: string; reported_citation?: string; source_url: string };
type Event = { treatment: string; source_judgment: string; source_court: string; source_decision_date: string; evidence_quote: string; source_url: string };
export default function PrecedentIntelligencePage() {
  const [citation, setCitation] = useState(""); const [matches, setMatches] = useState<Match[]>([]); const [selected, setSelected] = useState("");
  const [history, setHistory] = useState<{ treatment_status: string; events: Event[]; notice: string } | null>(null);
  const [error, setError] = useState(""); const [loading, setLoading] = useState(false);
  async function resolve(e: React.FormEvent) { e.preventDefault(); setLoading(true); setError(""); setHistory(null); setSelected("");
    try { const r = await fetch(`${API}/api/v1/precedents/citations/resolve?q=${encodeURIComponent(citation)}`); const d = await r.json(); if (!r.ok) throw new Error(d.detail || "Citation lookup failed"); setMatches(d.matches || []); if (!d.matches?.length) setError("No matching verified judgment record was found in the current database."); }
    catch (e) { setError(e instanceof Error ? e.message : "Lookup unavailable"); } finally { setLoading(false); } }
  async function loadHistory(id: string) { setSelected(id); setHistory(null); setError("");
    try { const r = await fetch(`${API}/api/v1/precedents/judgments/${id}/history`); const d = await r.json(); if (!r.ok) throw new Error(d.detail || "History lookup failed"); setHistory(d); }
    catch (e) { setError(e instanceof Error ? e.message : "History unavailable"); } }
  return <main className="mx-auto max-w-5xl px-5 py-10">
    <p className="text-sm font-semibold uppercase tracking-wider text-teal-700">Phase 26 · India</p><h1 className="mt-2 text-3xl font-bold">Precedent and Citation Intelligence</h1>
    <p className="mt-3 text-slate-600">Resolve citation-like text against verified judgment records and inspect independently reviewed treatment entries.</p>
    <form onSubmit={resolve} className="mt-7 flex flex-col gap-3 rounded-2xl border bg-white p-6 shadow-sm sm:flex-row">
      <label className="flex-1 text-sm font-medium">Case name or citation<input required minLength={3} maxLength={300} value={citation} onChange={e => setCitation(e.target.value)} className="mt-2 w-full rounded-xl border p-3" placeholder="Example: 2024 INSC 123 or case title" /></label>
      <button disabled={loading} className="self-end rounded-xl bg-teal-700 px-6 py-3 font-semibold text-white disabled:opacity-50">{loading ? "Checking..." : "Resolve citation"}</button>
    </form>
    {error && <p role="alert" className="mt-4 rounded-xl bg-amber-50 p-4 text-sm text-amber-900">{error}</p>}
    <section className="mt-6 space-y-4">{matches.map(m => <article key={m.judgment_id} className="rounded-2xl border bg-white p-5">
      <p className="text-xs font-semibold uppercase text-teal-700">{m.court} · {m.court_level.replaceAll("_", " ")}</p><h2 className="mt-2 text-lg font-bold">{m.case_title}</h2>
      <p className="mt-1 text-sm text-slate-600">{m.neutral_citation || m.reported_citation || "Citation not recorded"} · {new Date(m.decision_date).toLocaleDateString("en-IN")}</p>
      <div className="mt-3 flex flex-wrap gap-4"><a className="font-semibold text-teal-800 underline" href={m.source_url} target="_blank" rel="noreferrer">Original source</a><button onClick={() => loadHistory(m.judgment_id)} className="font-semibold text-teal-800 underline">View treatment history</button></div>
      {selected === m.judgment_id && history && <div className="mt-4 rounded-xl bg-slate-50 p-4"><h3 className="font-bold">Recorded treatment: {history.treatment_status.replaceAll("_", " ")}</h3><p className="mt-2 text-sm text-slate-600">{history.notice}</p>{history.events.length ? history.events.map((ev, i) => <div key={i} className="mt-4 border-t pt-3"><p className="font-semibold capitalize">{ev.treatment}</p><p className="text-sm">{ev.source_judgment} · {ev.source_court} · {new Date(ev.source_decision_date).toLocaleDateString("en-IN")}</p><blockquote className="mt-2 border-l-2 pl-3 text-sm text-slate-700">{ev.evidence_quote}</blockquote><a href={ev.source_url} target="_blank" rel="noreferrer" className="mt-2 inline-block text-sm text-teal-800 underline">Review source record</a></div>) : <p className="mt-3 text-sm">No verified treatment entries are recorded.</p>}</div>}
    </article>)}</section>
    <aside className="mt-8 rounded-xl bg-slate-100 p-5 text-sm leading-6 text-slate-700"><strong>Legal limitation:</strong> This is not a complete citator. A missing treatment record does not establish that a judgment remains good law. Treatment entries appear only after independent administrator review. Conflicting entries and appeal history require qualified legal review. This tool provides legal information, not legal advice.</aside>
  </main>;
}
