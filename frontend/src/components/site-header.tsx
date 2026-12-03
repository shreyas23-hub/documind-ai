
import Link from "next/link";
import { Brand } from "./brand";

export function SiteHeader() {
  return (
    <header className="border-b border-line bg-white/90">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4">
        <Brand />
        <nav className="hidden items-center gap-7 text-sm font-medium text-slate-600 md:flex">
          <a href="#citizens">For citizens</a><a href="#advocates">For advocates</a><a href="#safety">Safety</a><Link href="/legal-research">Legal research</Link><Link href="/case-law">Case law</Link><Link href="/multilingual">Languages</Link><Link href="/voice-assistant">Voice assistant</Link>
        </nav>
        <div className="flex items-center gap-3">
          <Link className="hidden text-sm font-semibold text-ink sm:block" href="/login">Log in</Link>
          <Link className="rounded-xl bg-ink px-4 py-2.5 text-sm font-semibold text-white hover:bg-navy" href="/register">Get started</Link>
        </div>
      </div>
    </header>
  );
}
