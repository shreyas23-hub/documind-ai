
import Link from "next/link";
import { Brand } from "@/components/brand";

export default function CitizenPage() {
  return <main className="min-h-screen"><header className="border-b border-line bg-white px-5 py-4"><Brand/></header><section className="mx-auto max-w-5xl px-5 py-12"><p className="text-sm font-bold uppercase tracking-widest text-teal">Citizen workspace preview</p><h1 className="mt-3 text-3xl font-bold">Legal information, made easier to understand.</h1><p className="mt-3 max-w-2xl leading-7 text-slate-600">This dashboard is a layout preview. Legal question answering will be added after the verified legal knowledge and AI pipeline is implemented.</p><div className="mt-8 rounded-2xl border border-line bg-white p-6 shadow-soft"><label className="block text-sm font-semibold">Describe the legal issue<textarea disabled rows={5} placeholder="The legal assistant will be available in a later phase." className="mt-3 w-full resize-none rounded-xl border border-line bg-slate-50 p-4 text-sm"/></label><button disabled className="mt-4 rounded-xl bg-slate-300 px-5 py-3 text-sm font-semibold text-slate-600">Legal assistant coming in a later phase</button></div><Link href="/" className="mt-7 inline-block text-sm font-semibold text-teal">← Back to home</Link></section></main>;
}
