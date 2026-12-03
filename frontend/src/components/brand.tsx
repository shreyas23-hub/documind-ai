
import { Scale } from "lucide-react";

export function Brand({ light = false }: { light?: boolean }) {
  return (
    <a href="/" className={`inline-flex items-center gap-2 font-bold tracking-tight ${light ? "text-white" : "text-ink"}`}>
      <span className="grid h-9 w-9 place-items-center rounded-xl bg-teal text-white"><Scale size={19} /></span>
      <span className="text-xl">DocuMind<span className={light ? "text-teal-200" : "text-teal"}> AI</span></span>
    </a>
  );
}
