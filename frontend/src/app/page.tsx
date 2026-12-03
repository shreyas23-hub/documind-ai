
import Link from "next/link";
import { ArrowRight, BookOpenCheck, FileSearch, Languages, LockKeyhole, Scale, ShieldCheck, Sparkles } from "lucide-react";
import { SiteHeader } from "@/components/site-header";

const features = [
  { icon: Scale, title: "Understand the law", text: "Explore potentially relevant Indian laws with plain-language explanations and references." },
  { icon: FileSearch, title: "Understand documents", text: "A planned workspace for reviewing notices, agreements, FIRs and judgments." },
  { icon: Languages, title: "Indian languages", text: "Designed to grow from English, Hindi and Kannada toward broader language access." },
  { icon: ShieldCheck, title: "Source-aware answers", text: "Legal references should be traceable to authoritative sources, not invented by AI." },
];

export default function Home() {
  return (
    <main>
      <SiteHeader />
      <section className="overflow-hidden bg-gradient-to-br from-[#102A43] via-[#123B5D] to-[#0F6B73] text-white">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-5 py-20 md:grid-cols-[1.15fr_.85fr] md:py-28">
          <div>
            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3 py-1.5 text-xs font-semibold text-teal-100"><Sparkles size={14}/> Legal information, made clearer</div>
            <h1 className="max-w-3xl text-4xl font-bold leading-tight tracking-tight md:text-6xl">Understand Indian law.<br/><span className="text-teal-200">Make informed next steps.</span></h1>
            <p className="mt-6 max-w-2xl text-base leading-7 text-slate-200 md:text-lg">DocuMind AI is being built to help citizens and legal professionals explore legal information, understand documents and find relevant sources.</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/register" className="inline-flex items-center gap-2 rounded-xl bg-white px-5 py-3 font-semibold text-ink hover:bg-teal-50">Explore the platform <ArrowRight size={17}/></Link>
              <Link href="/login" className="rounded-xl border border-white/30 px-5 py-3 font-semibold text-white hover:bg-white/10">Log in</Link>
            </div>
            <p className="mt-5 text-xs text-slate-300">Early development preview. Not a substitute for advice from a qualified advocate.</p>
          </div>
          <div className="rounded-3xl border border-white/15 bg-white/10 p-5 shadow-2xl backdrop-blur">
            <div className="rounded-2xl bg-white p-5 text-ink">
              <div className="flex items-center justify-between border-b border-line pb-4"><span className="font-semibold">Legal research workspace</span><span className="rounded-full bg-teal-50 px-2.5 py-1 text-xs font-semibold text-teal">Preview</span></div>
              <p className="mt-5 text-sm font-semibold text-slate-500">EXAMPLE QUESTION</p>
              <p className="mt-2 rounded-xl bg-mist p-4 text-sm leading-6">“I paid for a product online but it was never delivered. What options might I have?”</p>
              <div className="mt-5 flex items-center gap-2 text-sm font-semibold"><BookOpenCheck className="text-teal" size={18}/> Planned answer format</div>
              <div className="mt-3 space-y-2">{["Relevant legal sources","Plain-language explanation","Questions that may affect the answer"].map(x=><div key={x} className="rounded-lg border border-line px-3 py-2 text-sm text-slate-600">{x}</div>)}</div>
              <p className="mt-4 text-xs leading-5 text-slate-500">Illustrative interface only. No legal research is performed by this preview.</p>
            </div>
          </div>
        </div>
      </section>
      <section className="mx-auto max-w-7xl px-5 py-16">
        <div className="max-w-2xl"><p className="text-sm font-bold uppercase tracking-widest text-teal">What we are building</p><h2 className="mt-3 text-3xl font-bold tracking-tight md:text-4xl">Legal tools for different needs</h2><p className="mt-4 leading-7 text-slate-600">A shared foundation for accessible legal information and professional research workflows.</p></div>
        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">{features.map(({icon:Icon,title,text})=><article key={title} className="rounded-2xl border border-line bg-white p-6 shadow-soft"><div className="grid h-11 w-11 place-items-center rounded-xl bg-teal-50 text-teal"><Icon size={21}/></div><h3 className="mt-5 font-bold">{title}</h3><p className="mt-2 text-sm leading-6 text-slate-600">{text}</p></article>)}</div>
      </section>
      <section id="citizens" className="bg-white py-16"><div className="mx-auto grid max-w-7xl gap-8 px-5 md:grid-cols-2"><div className="rounded-3xl bg-mist p-8"><p className="text-sm font-bold uppercase tracking-widest text-teal">Free access</p><h2 className="mt-3 text-2xl font-bold">Citizen mode</h2><p className="mt-3 leading-7 text-slate-600">Designed for people who want to understand legal terms, explore possible rights and learn about general next steps.</p><ul className="mt-5 space-y-2 text-sm text-slate-700"><li>• Everyday-language questions</li><li>• Plain-language legal explanations</li><li>• Source references where available</li></ul></div><div id="advocates" className="rounded-3xl bg-[#102A43] p-8 text-white"><p className="text-sm font-bold uppercase tracking-widest text-teal-200">Professional plan planned</p><h2 className="mt-3 text-2xl font-bold">Advocate mode</h2><p className="mt-3 leading-7 text-slate-300">A planned research workspace for legal professionals, with deeper document and case-law workflows.</p><ul className="mt-5 space-y-2 text-sm text-slate-200"><li>• Advanced legal research</li><li>• Judgment and document analysis</li><li>• Case organization and drafting support</li></ul></div></div></section>
      <section id="safety" className="mx-auto max-w-7xl px-5 py-16"><div className="flex flex-col gap-5 rounded-3xl border border-teal-100 bg-teal-50 p-8 md:flex-row md:items-center"><LockKeyhole className="shrink-0 text-teal" size={32}/><div><h2 className="text-xl font-bold">Privacy and accuracy are design priorities</h2><p className="mt-2 max-w-4xl text-sm leading-6 text-slate-700">The platform is under development. Do not submit confidential or sensitive documents to this preview. AI-generated information can be incomplete or incorrect and must be checked against authoritative sources and a qualified advocate.</p></div></div></section>
      <footer className="border-t border-line bg-white"><div className="mx-auto flex max-w-7xl flex-col gap-3 px-5 py-8 text-sm text-slate-500 sm:flex-row sm:items-center sm:justify-between"><span>© {new Date().getFullYear()} DocuMind AI. Development preview.</span><span>General legal information only. Not legal advice.</span></div></footer>
    </main>
  );
}
