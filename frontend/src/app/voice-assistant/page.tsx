"use client";

import { useEffect, useRef, useState } from "react";
import { createClient } from "@/lib/supabase-browser";

const API = process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000";
type VoiceLanguage = { code: string; name: string; recognition: string; speech: string; answer: string };
type Citation = { source_id?: string; act?: string; section?: string; heading?: string; source_url?: string; text?: string; score?: number };
type SpeechRecognitionAlternativeLike = { transcript: string };
type SpeechRecognitionResultLike = { 0: SpeechRecognitionAlternativeLike; isFinal: boolean };
type SpeechRecognitionEventLike = { resultIndex: number; results: ArrayLike<SpeechRecognitionResultLike> };
type SpeechRecognitionLike = {
  lang: string; continuous: boolean; interimResults: boolean; maxAlternatives: number;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null; start: () => void; stop: () => void; abort: () => void;
};
type SpeechRecognitionConstructor = new () => SpeechRecognitionLike;
declare global { interface Window { SpeechRecognition?: SpeechRecognitionConstructor; webkitSpeechRecognition?: SpeechRecognitionConstructor } }

export default function VoiceAssistantPage() {
  const [languages, setLanguages] = useState<VoiceLanguage[]>([]);
  const [language, setLanguage] = useState("en");
  const [transcript, setTranscript] = useState("");
  const [interim, setInterim] = useState("");
  const [answer, setAnswer] = useState("");
  const [citations, setCitations] = useState<Citation[]>([]);
  const [disclaimer, setDisclaimer] = useState("");
  const [consent, setConsent] = useState(false);
  const [listening, setListening] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);

  useEffect(() => {
    fetch(`${API}/api/v1/voice-assistant/languages`).then(r => r.json()).then(d => setLanguages(d.languages || [])).catch(() => setError("Could not load voice languages."));
    return () => { recognitionRef.current?.abort(); if (typeof window !== "undefined") window.speechSynthesis?.cancel(); };
  }, []);

  function startListening() {
    setError(""); setInterim("");
    if (!consent) { setError("Please review and accept the voice-processing notice first."); return; }
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) { setError("Speech recognition is not supported in this browser. Type your question instead or try a supported browser."); return; }
    const selected = languages.find(x => x.code === language);
    const recognition = new SpeechRecognition();
    recognition.lang = selected?.recognition || "en-IN";
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;
    recognition.onresult = (event) => {
      let finalText = ""; let interimText = "";
      for (let i = 0; i < event.results.length; i++) {
        const item = event.results[i];
        if (item.isFinal) finalText += item[0].transcript;
        else interimText += item[0].transcript;
      }
      if (finalText) setTranscript(current => `${current} ${finalText}`.trim());
      setInterim(interimText);
    };
    recognition.onerror = event => { setError(`Speech recognition error: ${event.error}. You can type your question instead.`); setListening(false); };
    recognition.onend = () => { setListening(false); setInterim(""); };
    recognitionRef.current = recognition;
    try { recognition.start(); setListening(true); } catch { setError("Could not start microphone recognition. Check browser permissions and try again."); setListening(false); }
  }

  function stopListening() { recognitionRef.current?.stop(); setListening(false); }

  async function askQuestion(e: React.FormEvent) {
    e.preventDefault(); setError(""); setAnswer(""); setCitations([]); setLoading(true);
    try {
      const supabase = createClient();
      const { data } = await supabase.auth.getSession();
      const token = data.session?.access_token;
      if (!token) throw new Error("Please sign in again.");
      const response = await fetch(`${API}/api/v1/voice-assistant/ask`, {
        method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ transcript: transcript.trim(), language_code: language })
      });
      const dataJson = await response.json();
      if (!response.ok) throw new Error(dataJson.detail || "Could not process your question.");
      setAnswer(dataJson.answer || "No answer returned.");
      setCitations(dataJson.citations || []);
      setDisclaimer(dataJson.disclaimer || "General legal information only, not legal advice.");
    } catch (err) { setError(err instanceof Error ? err.message : "Voice assistant unavailable."); }
    finally { setLoading(false); }
  }

  function speakAnswer() {
    if (!answer || !window.speechSynthesis) return;
    window.speechSynthesis.cancel();
    const selected = languages.find(x => x.code === language);
    const utterance = new SpeechSynthesisUtterance(answer);
    utterance.lang = selected?.speech || "en-IN";
    utterance.rate = 0.92;
    window.speechSynthesis.speak(utterance);
  }

  return <main className="mx-auto max-w-4xl px-5 py-10">
    <p className="text-sm font-semibold uppercase tracking-wider text-teal-700">Phase 14 · Voice access</p>
    <h1 className="mt-2 text-3xl font-bold text-ink">Voice-Based Legal Assistant</h1>
    <p className="mt-3 text-slate-600">Ask an Indian legal-information question by speaking or typing. Review the transcript before sending it.</p>
    <section className="mt-7 rounded-2xl border bg-white p-6 shadow-sm">
      <label className="block text-sm font-medium">Question language
        <select value={language} onChange={e => setLanguage(e.target.value)} className="mt-2 block w-full rounded-xl border p-3">
          {languages.map(x => <option key={x.code} value={x.code}>{x.name}</option>)}
        </select>
      </label>
      <div className="mt-5 flex flex-wrap gap-3">
        {!listening ? <button type="button" onClick={startListening} className="rounded-xl bg-teal-700 px-5 py-3 font-semibold text-white">Start microphone</button> : <button type="button" onClick={stopListening} className="rounded-xl bg-slate-800 px-5 py-3 font-semibold text-white">Stop listening</button>}
        <button type="button" onClick={() => { setTranscript(""); setInterim(""); setAnswer(""); setCitations([]); window.speechSynthesis?.cancel(); }} className="rounded-xl border px-5 py-3 font-semibold">Clear</button>
      </div>
      {listening && <p className="mt-3 text-sm text-teal-800" aria-live="polite">Listening. Speak clearly, then stop.</p>}
      {interim && <p className="mt-2 text-sm text-slate-500">Recognizing: {interim}</p>}
      <form onSubmit={askQuestion} className="mt-5 space-y-4">
        <label className="block text-sm font-medium">Review or edit your question<textarea value={transcript} onChange={e => setTranscript(e.target.value)} required maxLength={3000} rows={5} className="mt-2 w-full rounded-xl border p-3" placeholder="Your recognized speech appears here. You can also type your question." /></label>
        <label className="flex items-start gap-3 text-sm text-slate-700"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} className="mt-1" />I understand that my browser's speech-recognition service may send microphone audio to its provider. When I submit, the transcript is sent to DocuMind AI and may be sent to its configured AI provider for an answer. I will not use confidential client information here.</label>
        <button disabled={loading || !transcript.trim() || !consent} className="rounded-xl bg-ink px-6 py-3 font-semibold text-white disabled:opacity-50">{loading ? "Researching..." : "Ask legal question"}</button>
      </form>
    </section>
    {error && <p role="alert" className="mt-4 rounded-xl bg-red-50 p-4 text-sm text-red-800">{error}</p>}
    {answer && <section className="mt-6 rounded-2xl border bg-white p-6"><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-xl font-bold">Answer</h2><button type="button" onClick={speakAnswer} className="rounded-xl border px-4 py-2 text-sm font-semibold">Read answer aloud</button></div><p className="mt-4 whitespace-pre-wrap leading-7 text-slate-800">{answer}</p>{citations.length > 0 && <div className="mt-6 border-t pt-4"><h3 className="font-semibold">Sources returned</h3><ul className="mt-3 space-y-3">{citations.map((c, i) => <li key={c.source_id || i} className="rounded-xl bg-slate-50 p-3 text-sm"><p className="font-semibold">{c.act || "Source"}{c.section ? ` · Section ${c.section}` : ""}{c.heading ? ` · ${c.heading}` : ""}</p>{c.source_url && <a className="mt-1 inline-block text-teal-800 underline" href={c.source_url} target="_blank" rel="noreferrer">Open source</a>}</li>)}</ul></div>}<p className="mt-5 text-xs text-slate-500">{disclaimer}</p></section>}
    <aside className="mt-6 rounded-xl bg-amber-50 p-4 text-sm text-amber-900">Voice recognition is browser-dependent and may be processed remotely. Speech recognition can mishear names, dates and legal section numbers. Always edit and verify the transcript. This tool provides general legal information, not legal advice. It cannot determine guilt, liability or case outcome.</aside>
  </main>;
}
