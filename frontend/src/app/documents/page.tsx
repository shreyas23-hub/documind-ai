import { redirect } from "next/navigation";
import Link from "next/link";
import { createClient } from "@/lib/supabase-server";
import { DocumentManager } from "@/components/document-manager";
import { SignOutButton } from "@/components/sign-out-button";

export default async function DocumentsPage() {
  const supabase = await createClient();
  const { data: { user } } = await supabase.auth.getUser();
  if (!user) redirect("/login");
  return <main className="min-h-screen bg-slate-50 px-5 py-10"><div className="mx-auto max-w-4xl"><div className="flex items-center justify-between"><Link href="/dashboard" className="font-bold text-ink">DocuMind AI</Link><SignOutButton /></div><h1 className="mt-10 text-3xl font-bold text-ink">Document management</h1><p className="mt-2 text-slate-600">Signed in as {user.email}</p><DocumentManager /></div></main>;
}
