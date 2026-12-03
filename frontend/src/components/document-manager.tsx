"use client";

import { useCallback, useEffect, useState } from "react";
import { createClient } from "@/lib/supabase-browser";

type DocumentRecord = {
  id: string;
  original_filename: string;
  mime_type: string;
  size_bytes: number;
  processing_status: string;
  created_at: string | null;
};

const API = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
const MAX_BYTES = 10 * 1024 * 1024;

export function DocumentManager() {
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [analysis, setAnalysis] = useState<Record<string, any> | null>(null);
  const [analysisDocumentId, setAnalysisDocumentId] = useState<string | null>(null);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<Record<string, any> | null>(null);
  const [casePreparation, setCasePreparation] = useState<Record<string, any> | null>(null);
  const [casePreparationDocumentId, setCasePreparationDocumentId] = useState<string | null>(null);

  const request = useCallback(async (path: string, init: RequestInit = {}) => {
    const supabase = createClient();
    const { data, error } = await supabase.auth.getSession();
    if (error || !data.session?.access_token) throw new Error("Your session expired. Please sign in again.");
    const response = await fetch(`${API}${path}`, {
      ...init,
      headers: { Authorization: `Bearer ${data.session.access_token}`, ...(init.headers || {}) },
    });
    if (!response.ok) {
      let detail = "Request failed";
      try { detail = (await response.json()).detail || detail; } catch { /* keep safe fallback */ }
      throw new Error(detail);
    }
    if (response.status === 204) return null;
    return response.json();
  }, []);

  const refresh = useCallback(async () => {
    try { setDocuments(await request("/api/v1/documents")); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Could not load documents"); }
  }, [request]);

  useEffect(() => { void refresh(); }, [refresh]);

  async function upload() {
    if (!file) return;
    if (file.size > MAX_BYTES) { setMessage("Maximum file size is 10 MB."); return; }
    if (!/\.(pdf|docx)$/i.test(file.name)) { setMessage("Only PDF and DOCX files are accepted."); return; }
    setBusy(true); setMessage("");
    try {
      const form = new FormData(); form.append("file", file);
      await request("/api/v1/documents", { method: "POST", body: form });
      setFile(null);
      const input = document.getElementById("document-file") as HTMLInputElement | null;
      if (input) input.value = "";
      setMessage("Document uploaded to private storage.");
      await refresh();
    } catch (error) { setMessage(error instanceof Error ? error.message : "Upload failed"); }
    finally { setBusy(false); }
  }

  async function openDocument(id: string) {
    setBusy(true); setMessage("");
    try {
      const result = await request(`/api/v1/documents/${id}/signed-url`, { method: "POST" });
      window.open(result.signed_url, "_blank", "noopener,noreferrer");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not open document"); }
    finally { setBusy(false); }
  }

  async function analyzeDocument(id: string) {
    setBusy(true); setMessage(""); setAnalysis(null); setAnalysisDocumentId(id); setAnswer(null);
    try {
      const result = await request(`/api/v1/documents/${id}/analyze`, { method: "POST" });
      setAnalysis(result.analysis);
      setMessage(result.processing_status === "no_text_detected" ? "No selectable text found. This may be a scanned PDF; OCR is not available yet." : "Document text extracted and analyzed.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Analysis failed"); }
    finally { setBusy(false); }
  }

  async function prepareCase(id: string) {
    const confirmed = window.confirm("This sends extracted document text to the AI provider configured by the service operator. Continue only if you are authorized to share this document and have reviewed the provider privacy terms.");
    if (!confirmed) return;
    setBusy(true); setMessage(""); setCasePreparation(null); setCasePreparationDocumentId(id);
    try {
      const result = await request(`/api/v1/documents/${id}/case-preparation`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ confirm_external_ai_processing: true }) });
      setCasePreparation(result); setMessage("Preliminary case preparation generated. Verify every item against the original document.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Case preparation failed"); }
    finally { setBusy(false); }
  }

  async function askDocument(id: string) {
    if (question.trim().length < 3) { setMessage("Enter a question with at least 3 characters."); return; }
    setBusy(true); setMessage(""); setAnswer(null);
    try { setAnswer(await request(`/api/v1/documents/${id}/ask`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question }) })); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Question search failed"); }
    finally { setBusy(false); }
  }

  async function removeDocument(id: string) {
    if (!window.confirm("Permanently delete this document?")) return;
    setBusy(true); setMessage("");
    try { await request(`/api/v1/documents/${id}`, { method: "DELETE" }); setMessage("Document deleted."); await refresh(); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Delete failed"); }
    finally { setBusy(false); }
  }

  return (
    <section className="mt-8 rounded-2xl border border-line bg-white p-6 shadow-soft">
      <h2 className="text-xl font-bold text-ink">Private legal documents</h2>
      <p className="mt-2 text-sm text-slate-600">Upload PDF or DOCX files up to 10 MB. Analyze extracts selectable text, dates and legal references. Prepare case creates a structured preliminary summary using the configured AI provider after a separate confirmation. The provider receives extracted document text.</p>
      <div className="mt-5 flex flex-col gap-3 sm:flex-row sm:items-center">
        <input id="document-file" type="file" accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" onChange={(e) => setFile(e.target.files?.[0] || null)} className="block w-full text-sm text-slate-600 file:mr-3 file:rounded-lg file:border-0 file:bg-slate-100 file:px-4 file:py-2 file:font-semibold" />
        <button disabled={!file || busy} onClick={upload} className="rounded-xl bg-ink px-5 py-3 text-sm font-semibold text-white disabled:opacity-50">{busy ? "Working..." : "Upload"}</button>
      </div>
      {message && <p role="status" className="mt-4 text-sm text-teal">{message}</p>}
      <div className="mt-6 space-y-3">
        {documents.length === 0 ? <p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-500">No documents uploaded yet.</p> : documents.map((doc) => (
          <div key={doc.id} className="flex flex-col gap-3 rounded-xl border border-line p-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="min-w-0"><p className="break-all font-semibold text-ink">{doc.original_filename}</p><p className="mt-1 text-xs text-slate-500">{(doc.size_bytes / 1024).toFixed(1)} KB · {doc.processing_status} · {doc.created_at ? new Date(doc.created_at).toLocaleString() : ""}</p></div>
            <div className="flex shrink-0 flex-wrap gap-2"><button disabled={busy} onClick={() => openDocument(doc.id)} className="rounded-lg border border-line px-3 py-2 text-sm font-semibold text-ink">Open</button><button disabled={busy} onClick={() => analyzeDocument(doc.id)} className="rounded-lg border border-teal px-3 py-2 text-sm font-semibold text-teal">Analyze</button><button disabled={busy} onClick={() => prepareCase(doc.id)} className="rounded-lg bg-ink px-3 py-2 text-sm font-semibold text-white">Prepare case</button><button disabled={busy} onClick={() => removeDocument(doc.id)} className="rounded-lg border border-line px-3 py-2 text-sm font-semibold text-slate-600">Delete</button></div>
            {casePreparation && casePreparationDocumentId === doc.id && <div className="mt-4 w-full rounded-xl border border-teal/30 bg-slate-50 p-4 text-sm sm:basis-full"><h3 className="text-lg font-bold text-ink">Preliminary case preparation</h3><p className="mt-2"><strong>Document type:</strong> {casePreparation.document_type || "Not identified"}</p><p className="mt-2">{casePreparation.case_overview || "No overview returned."}</p>{([ ["Parties", "parties"], ["Key facts", "key_facts"], ["Timeline", "timeline"], ["Claims and allegations", "claims_and_allegations"], ["Responses and defences", "responses_and_defences"], ["Documents and evidence", "documents_and_evidence"], ["Dates and deadlines", "deadlines_and_dates"], ["Obligations and actions", "obligations_and_actions"], ["Potential legal issues", "potential_legal_issues"], ["Missing information", "missing_information"], ["Questions for an advocate", "questions_for_advocate"] ] as [string, string][]).map(([label, key]) => <div key={key} className="mt-4"><h4 className="font-bold text-ink">{label}</h4>{(casePreparation[key] || []).length ? <ul className="mt-1 list-disc space-y-2 pl-5">{casePreparation[key].map((item: any, i: number) => <li key={i}><span>{item.statement}</span>{item.evidence_quote && <blockquote className="mt-1 border-l-2 border-teal pl-3 text-slate-600">“{item.evidence_quote}” <span className="text-xs">{item.evidence_verified ? `Verified text match, page ${item.page}` : "Quote not verified"}</span></blockquote>}</li>)}</ul> : <p className="mt-1 text-slate-500">No information identified.</p>}</div>)}<p className="mt-4 text-xs text-slate-500">{casePreparation.disclaimer}</p><p className="mt-1 text-xs text-slate-500">Source coverage: {casePreparation.source_coverage?.characters_sent} characters sent of {casePreparation.source_coverage?.characters_extracted} extracted. {casePreparation.source_coverage?.truncated ? "The document was truncated before AI analysis." : "All extracted text was within the configured limit."}</p></div>}
            {analysis && analysisDocumentId === doc.id && <div className="mt-4 w-full rounded-xl bg-slate-50 p-4 text-sm sm:basis-full"><h3 className="font-bold text-ink">Document analysis</h3><p className="mt-2 font-semibold">Extractive summary</p><ul className="mt-1 list-disc space-y-1 pl-5">{(analysis.summary || []).map((line: string, i: number) => <li key={i}>{line}</li>)}</ul><p className="mt-3"><strong>Dates:</strong> {(analysis.dates || []).join(", ") || "None detected"}</p><p className="mt-1"><strong>Legal references:</strong> {(analysis.legal_references || []).join(", ") || "None detected"}</p><p className="mt-2 text-xs text-slate-500">{analysis.note} {analysis.citation_unit ? `Locations: ${analysis.citation_unit}.` : ""}</p><div className="mt-4 flex flex-col gap-2 sm:flex-row"><input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask a question about this document" className="min-w-0 flex-1 rounded-lg border border-line px-3 py-2"/><button disabled={busy} onClick={() => askDocument(doc.id)} className="rounded-lg bg-ink px-4 py-2 font-semibold text-white">Search document</button></div>{answer && <div className="mt-3 rounded-lg border border-line bg-white p-3"><p>{answer.answer}</p><ul className="mt-2 space-y-2">{(answer.evidence || []).map((item: any, i: number) => <li key={i} className="border-l-2 border-teal pl-3"><strong>{answer.citation_unit}: {item.page}</strong><p>{item.text}</p></li>)}</ul><p className="mt-2 text-xs text-slate-500">{answer.disclaimer}</p></div>}</div>}
          </div>
        ))}
      </div>
      <p className="mt-5 text-xs leading-5 text-slate-500">Do not upload documents unless you have the right to do so. This development build has not undergone independent security testing. Avoid uploading highly sensitive or time-critical case material until deployment, backups, retention, and access controls have been verified.</p>
    </section>
  );
}
