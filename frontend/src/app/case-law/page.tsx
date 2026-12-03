"use client";
import { useState } from "react";
import { createClient } from "@/lib/supabase-browser";

type Hit = {
  id: string; court: string; court_level: string; case_title: string;
  neutral_citation?: string; reported_citation?: string; case_number?: string;
  decision_date: string; bench?: string; judges?: string; headnote?: string;
  excerpt: string; source_url: string; source_reference: string; text_sha256: string;
};
type Analysis = { judgment: { case_title: string; court: string; citation?: string; source_url: string; text_sha256: string }; analysis: Record<string, unknown>; analysis_metadata: { model_input_truncated: boolean; notice: string } };
const API = process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000";
const sections = ["case_overview", "material_facts", "legal_issues", "petitioner_arguments", "respondent_arguments", "court_reasoning", "holding", "disposition", "cited_cases", "statutory_references", "limitations"];
function displayValue(value: unknown): string {
  if (typeof value === "string") return value;
  if (!Array.isArray(value)) return "Not stated in the generated analysis.";
  if (!value.length) return "No item extracted.";
  return value.map((item: any) => {
    if (typeof item === "string") return `• ${item}`;
    return `• ${item.statement || "No statement"}${item.evidence_quote ? `\nEvidence: “${item.evidence_quote}” (${item.evidence_verified ? "exact text match" : "not verified"})` : "\nNo evidence quote supplied"}`;
  }).join("\n\n");
}
export default function CaseLawPage() {
  const [q, setQ] = useState(""); const [court, setCourt] = useState(""); const [level, setLevel] = useState("");
  const [from, setFrom] = useState(""); const [to, setTo] = useState(""); const [hits, setHits] = useState<Hit[]>([]);
  const [error, setError] = useState(""); const [notice, setNotice] = useState(""); const [loading, setLoading] = useState(false);
  const [analysis, setAnalysis] = useState<Record<string, Analysis>>({}); const [analyzing, setAnalyzing] = useState<string | null>(null);
  async function search(e: React.FormEvent) {
    e.preventDefault(); setLoading(true); setError(""); setNotice(""); setHits([]); setAnalysis({});
    try { const p = new URLSearchParams({ q, limit: "20" }); if (court) p.set("court", court); if (level) p.set("court_level", level); if (from) p.set("from_date", `${from}T00:00:00`); if (to) p.set("to_date", `${to}T23:59:59`);
      const r = await fetch(`${API}/api/v1/case-law/search?${p}`); const d = await r.json(); if (!r.ok) throw new Error(d.detail || "Search failed"); setHits(d.results || []); setNotice(d.notice || "");
    } catch (e) { setError(e instanceof Error ? e.message : "Search unavailable"); } finally { setLoading(false); }
  }
  async function runAnalysis(id: string) {
    setAnalyzing(id); setError("");
    try { const supabase = createClient(); const { data } = await supabase.auth.getSession(); const token = data.session?.access_token; if (!token) throw new Error("Sign in to use AI judgment analysis.");
      const r = await fetch(`${API}/api/v1/judgment-analysis/${id}/analyze`, { method: "POST", headers: { Authorization: `Bearer ${token}` } }); const d = await r.json(); if (!r.ok) throw new Error(d.detail || "Analysis failed"); setAnalysis(prev => ({ ...prev, [id]: d }));
    } catch (e) { setError(e instanceof Error ? e.message : "Analysis unavailable"); } finally { setAnalyzing(null); }
  }
  return <main className="mx-auto max-w-5xl px-5 py-10">
    <p className="text-sm font-semibold uppercase tracking-wider text-teal-700">India only</p><h1 className="mt-2 text-3xl font-bold">Indian Case-Law Research</h1>
    <p className="mt-3 text-slate-600">Search the locally curated, independently verified judgment collection. Court websites are not automatically scraped.</p>
    <form onSubmit={search} className="mt-7 space-y-4 rounded-2xl border bg-white p-6 shadow-sm">
      <label className="block text-sm font-medium">Case name, citation, judge or legal issue<input required minLength={2} maxLength={1000} value={q} onChange={e => setQ(e.target.value)} className="mt-2 w-full rounded-xl border p-3" placeholder="Example: Kesavananda Bharati or 2024 INSC" /></label>
      <div className="grid gap-4 sm:grid-cols-2"><label className="text-sm font-medium">Court name<input value={court} onChange={e => setCourt(e.target.value)} className="mt-2 w-full rounded-xl border p-3" placeholder="Supreme Court of India" /></label>
        <label className="text-sm font-medium">Court level<select value={level} onChange={e => setLevel(e.target.value)} className="mt-2 w-full rounded-xl border p-3"><option value="">All courts</option><option value="supreme_court">Supreme Court</option><option value="high_court">High Court</option><option value="district_court">District Court</option><option value="tribunal">Tribunal</option></select></label>
        <label className="text-sm font-medium">From date<input type="date" value={from} onChange={e => setFrom(e.target.value)} className="mt-2 w-full rounded-xl border p-3" /></label><label className="text-sm font-medium">To date<input type="date" value={to} onChange={e => setTo(e.target.value)} className="mt-2 w-full rounded-xl border p-3" /></label></div>
      <button disabled={loading} className="rounded-xl bg-teal-700 px-6 py-3 font-semibold text-white disabled:opacity-50">{loading ? "Searching..." : "Search verified judgments"}</button>{error && <p role="alert" className="text-sm text-red-700">{error}</p>}
    </form>
    <section className="mt-6 space-y-4">{hits.map(h => <article key={h.id} className="rounded-2xl border bg-white p-6">
      <p className="text-xs font-semibold uppercase text-teal-700">{h.court} · {h.court_level.replaceAll("_", " ")}</p><h2 className="mt-2 text-xl font-bold">{h.case_title}</h2>
      <p className="mt-1 text-sm text-slate-600">{h.neutral_citation || h.reported_citation || h.case_number || "Citation not recorded"} · {new Date(h.decision_date).toLocaleDateString("en-IN")}</p>
      {h.bench && <p className="mt-2 text-sm">Bench: {h.bench}</p>}{h.judges && <p className="mt-1 text-sm">Judges: {h.judges}</p>}{h.headnote && <p className="mt-3 text-sm font-medium">{h.headnote}</p>}
      <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-slate-700">{h.excerpt}{h.excerpt.length >= 5000 ? "…" : ""}</p>
      <a className="mt-4 inline-block font-semibold text-teal-800 underline" href={h.source_url} target="_blank" rel="noreferrer">Open original judgment source</a>
      <p className="mt-2 break-all text-xs text-slate-400">SHA-256: {h.text_sha256}</p>
      <button onClick={() => runAnalysis(h.id)} disabled={analyzing === h.id} className="mt-4 rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">{analyzing === h.id ? "Analyzing..." : "Analyze judgment with AI"}</button>
      {analysis[h.id] && <div className="mt-5 space-y-4 rounded-xl bg-slate-50 p-4"><h3 className="text-lg font-bold">AI-generated judgment reading aid</h3><p className="text-sm text-slate-600">{analysis[h.id].analysis_metadata.notice}</p>{analysis[h.id].analysis_metadata.model_input_truncated && <p className="text-sm font-semibold text-amber-800">The judgment was truncated before analysis. This output is not exhaustive.</p>}
        {sections.map(key => <section key={key}><h4 className="font-semibold capitalize">{key.replaceAll("_", " ")}</h4><p className="mt-1 whitespace-pre-wrap text-sm leading-6">{displayValue(analysis[h.id].analysis[key])}</p></section>)}
        <p className="text-xs text-slate-500">AI output may omit or misinterpret material. Exact quote matching does not validate legal interpretation. Verify every point against the complete official judgment.</p></div>}
    </article>)}</section>
    {notice && <p className="mt-6 rounded-xl bg-slate-100 p-4 text-sm text-slate-600">{notice}</p>}
    <p className="mt-4 rounded-xl bg-slate-100 p-4 text-sm text-slate-600">A judgment's relevance does not establish that it remains good law or applies to a particular matter. Check appeal, stay, reversal, overruling and later judicial treatment. General legal information only, not legal advice.</p>
  </main>;
}
