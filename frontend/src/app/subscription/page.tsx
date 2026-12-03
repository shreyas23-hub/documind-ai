"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { createClient } from "@/lib/supabase-browser";

const API = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
declare global { interface Window { Razorpay?: new (options: Record<string, unknown>) => { open: () => void }; } }

type Plan = { code: string; name: string; amount_paise: number; currency: string; duration_days: number; features: string[] };
export default function SubscriptionPage() {
  const [token,setToken]=useState(""); const [plans,setPlans]=useState<Plan[]>([]);
  const [active,setActive]=useState<{active:boolean;plan_code:string|null;current_period_end:string|null}>({active:false,plan_code:null,current_period_end:null});
  const [error,setError]=useState(""); const [notice,setNotice]=useState(""); const [busy,setBusy]=useState(false);
  useEffect(()=>{(async()=>{try{
    const supabase=createClient(); const {data}=await supabase.auth.getSession(); const t=data.session?.access_token||""; setToken(t);
    const [p,s]=await Promise.all([fetch(`${API}/api/v1/payments/plans`),fetch(`${API}/api/v1/payments/me`,{headers:{Authorization:`Bearer ${t}`}})]);
    if(p.ok)setPlans(await p.json()); if(s.ok)setActive(await s.json());
    const script=document.createElement("script"); script.src="https://checkout.razorpay.com/v1/checkout.js"; script.async=true; document.body.appendChild(script);
  }catch(e){setError(e instanceof Error?e.message:"Unable to load subscription details");}})();},[]);
  async function purchase(plan:Plan){
    if(!token){setError("Sign in first.");return;} setBusy(true);setError("");setNotice("");
    try{
      const r=await fetch(`${API}/api/v1/payments/orders`,{method:"POST",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:JSON.stringify({plan_code:plan.code})});
      const order=await r.json(); if(!r.ok)throw new Error(order.detail||"Could not create payment order");
      if(!window.Razorpay)throw new Error("Razorpay Checkout did not load. Check your connection and try again.");
      const checkout=new window.Razorpay({key:order.key_id,amount:order.amount,currency:order.currency,name:"DocuMind AI",description:order.plan,order_id:order.order_id,
        handler:async(response:Record<string,string>)=>{
          const v=await fetch(`${API}/api/v1/payments/verify`,{method:"POST",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:JSON.stringify(response)});
          const result=await v.json(); if(!v.ok)throw new Error(result.detail||"Payment verification failed");
          setNotice("Payment verified. Your subscription is active."); const sub=await fetch(`${API}/api/v1/payments/me`,{headers:{Authorization:`Bearer ${token}`}}); if(sub.ok)setActive(await sub.json());
        }, theme:{color:"#0f766e"}});
      checkout.open();
    }catch(e){setError(e instanceof Error?e.message:"Payment could not be started");}finally{setBusy(false);}
  }
  return <main className="min-h-screen bg-slate-50 px-5 py-10"><div className="mx-auto max-w-5xl">
    <Link href="/" className="text-sm font-semibold text-teal-800">← Home</Link>
    <p className="mt-8 text-sm font-bold uppercase tracking-widest text-teal-700">Advocate plans</p><h1 className="mt-2 text-3xl font-bold text-slate-900">Subscription and billing</h1>
    <p className="mt-3 max-w-3xl text-slate-600">Paid plans are available only to independently verified advocate accounts. Citizen legal information remains free.</p>
    {active.active&&<div className="mt-6 rounded-xl border border-teal-200 bg-teal-50 p-4"><strong>Active:</strong> {active.plan_code} · renew or expiry date: {active.current_period_end?new Date(active.current_period_end).toLocaleDateString():"Not available"}</div>}
    {error&&<p role="alert" className="mt-5 rounded-xl bg-rose-50 p-4 text-rose-800">{error}</p>}{notice&&<p className="mt-5 rounded-xl bg-teal-50 p-4 text-teal-800">{notice}</p>}
    <div className="mt-8 grid gap-5 md:grid-cols-2">{plans.map(p=><section key={p.code} className="rounded-2xl border bg-white p-6 shadow-sm"><h2 className="text-xl font-bold">{p.name}</h2><p className="mt-3 text-3xl font-bold">₹{(p.amount_paise/100).toLocaleString("en-IN")}<span className="text-sm font-normal text-slate-500"> / {p.duration_days} days</span></p><ul className="my-5 list-disc space-y-2 pl-5 text-sm text-slate-600">{p.features.map(f=><li key={f}>{f.replaceAll("_"," ")}</li>)}</ul><button disabled={busy||!token} onClick={()=>purchase(p)} className="w-full rounded-xl bg-teal-700 px-4 py-3 font-semibold text-white disabled:opacity-50">{busy?"Please wait":"Continue to secure payment"}</button></section>)}</div>
    <p className="mt-8 rounded-xl bg-amber-50 p-4 text-sm text-amber-900">Payments are processed by Razorpay. A successful browser callback is verified cryptographically by the backend. Configure and test webhooks before production. These plans are fixed-duration prepaid plans; automatic recurring billing is not enabled.</p>
  </div></main>;
}
