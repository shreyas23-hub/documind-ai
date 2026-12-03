"use client";

import { useState } from "react";
import { createClient } from "@/lib/supabase-browser";

type Citation = {
  source_id: string;
  source_type: string;
  act?: string;
  section?: string;
  heading?: string;
  document_name?: string;
  page?: number;
  text: string;
  source_url?: string;
};
type Result = {
  answer: string;
  citations: Citation[];
  grounding: string;
  disclaimer: string;
  legal_notice?: string;
  provider?: string;
  model?: string;
  configuration_note?: string;
};

const API = process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000";

export default function LegalAssistantPage() {
  const [question, setQuestion] = useState("");
  const [incidentDate, setIncidentDate] = useState("");
  const [language, setLanguage] = useState("English");
  const [documentId, setDocumentId] = useState("");
  const [shareDocumentWithAI, setShareDocumentWithAI] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<Result | null>(null);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const supabase = createClient();
      const { data } = await supabase.auth.getSession();
      const token = data.session?.access_token;
      if (!token) throw new Error("Please sign in first.");
      const response = await fetch(`${API}/api/v1/legal-assistant/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({
          question,
          language,
          incident_date: incidentDate || null,
          document_id: documentId.trim() || null,
          send_document_to_ai: documentId.trim() ? shareDocumentWithAI : false,
        }),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "The request failed.");
      setResult(payload);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to contact the legal assistant.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="mx-auto max-w-4xl px-5 py-10">
      <div className="mb-8">
        <p className="text-sm font-semibold uppercase tracking-wider text-teal-700">India only</p>
        <h1 className="mt-2 text-3xl font-bold">DocuMind Legal Assistant</h1>
        <p className="mt-3 text-slate-600">Ask a legal information question. The assistant retrieves reviewer-verified legal records and, optionally, passages from your own analyzed document. AI explanations are generated only from those retrieved excerpts and are withheld if a verifiable source citation is missing.</p>
      </div>
      <form onSubmit={submit} className="space-y-5 rounded-2xl border bg-white p-6 shadow-sm">
        <label className="block text-sm font-medium">Your question
          <textarea required minLength={5} maxLength={3000} value={question} onChange={e => setQuestion(e.target.value)} rows={5} className="mt-2 w-full rounded-xl border p-3" placeholder="Describe the issue and what you need to understand..." />
        </label>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="block text-sm font-medium">Incident date (important)
            <input type="date" value={incidentDate} onChange={e => setIncidentDate(e.target.value)} className="mt-2 w-full rounded-xl border p-3" />
          </label>
          <label className="block text-sm font-medium">Answer language
            <select value={language} onChange={e => setLanguage(e.target.value)} className="mt-2 w-full rounded-xl border p-3">
              {["English","Hindi","Kannada","Tamil","Telugu","Malayalam","Marathi","Bengali","Gujarati","Punjabi","Urdu","Odia","Assamese","Konkani","Manipuri","Nepali","Sanskrit"].map(x => <option key={x}>{x}</option>)}
            </select>
          </label>
        </div>
        <label className="block text-sm font-medium">Optional analyzed document ID
          <input value={documentId} onChange={e => setDocumentId(e.target.value)} className="mt-2 w-full rounded-xl border p-3" placeholder="Paste a document UUID from your document list" />
        </label>
        {documentId.trim() && <label className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-950">
          <input type="checkbox" checked={shareDocumentWithAI} onChange={e => setShareDocumentWithAI(e.target.checked)} className="mt-1" />
          <span>I explicitly consent to sending relevant extracted passages from this document to the configured external AI provider to generate an answer. Do not select this for confidential documents unless you have reviewed the provider's data-handling terms and have authority to share the content.</span>
        </label>}
        <button disabled={loading || (!!documentId.trim() && !shareDocumentWithAI)} className="rounded-xl bg-teal-700 px-6 py-3 font-semibold text-white disabled:opacity-50">{loading ? "Searching sources..." : "Ask DocuMind"}</button>
        {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      </form>
      {result && <section className="mt-8 space-y-5">
        <div className="rounded-2xl border bg-white p-6">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-xl font-bold">Response</h2>
            <span className="rounded-full bg-teal-50 px-3 py-1 text-xs text-teal-800">{result.grounding.replaceAll("_", " ")}</span>
          </div>
          <div className="whitespace-pre-wrap leading-7 text-slate-800">{result.answer}</div>
          {result.provider && <p className="mt-3 text-xs text-slate-500">AI provider: {result.provider} | Model: {result.model}</p>}
          {result.configuration_note && <p className="mt-3 rounded-lg bg-amber-50 p-3 text-sm text-amber-900">{result.configuration_note}</p>}
          <p className="mt-5 border-t pt-4 text-sm text-slate-600">{result.disclaimer}</p>
        </div>
        <div className="rounded-2xl border bg-white p-6">
          <h2 className="mb-4 text-xl font-bold">Retrieved sources</h2>
          {result.citations.length === 0 ? <p className="text-slate-600">No supporting source excerpts were retrieved.</p> : <div className="space-y-4">
            {result.citations.map(c => <article key={c.source_id} className="rounded-xl bg-slate-50 p-4">
              <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">{c.source_type === "user_document" ? "User-provided document excerpt, not verified law" : "Verified legal database source"}</p>
              <p className="font-semibold">{c.act || c.document_name || "Source"} {c.section ? `, Section ${c.section}` : ""} {c.page ? `, Page ${c.page}` : ""}</p>
              {c.heading && <p className="text-sm text-slate-600">{c.heading}</p>}
              <p className="mt-2 whitespace-pre-wrap text-sm leading-6">{c.text}</p>
              {c.source_url && <a className="mt-2 inline-block text-sm text-teal-800 underline" href={c.source_url} target="_blank" rel="noreferrer">Open official source</a>}
              <p className="mt-2 break-all text-xs text-slate-500">{c.source_id}</p>
            </article>)}
          </div>}
        </div>
      </section>}
      <p className="mt-8 text-xs leading-5 text-slate-500">DocuMind provides general legal information, not legal advice. Do not rely on an AI response to make urgent legal decisions. Contact a qualified Indian advocate. In an emergency, contact local emergency services.</p>
    </main>
  );
}
