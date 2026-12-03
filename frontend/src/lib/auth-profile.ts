import { createClient } from "./supabase-browser";

export async function initializeCitizenProfile(displayName: string) {
  const supabase = createClient();
  const { data: { session } } = await supabase.auth.getSession();
  if (!session) throw new Error("Your session expired. Please sign in again.");
  const base = process.env.NEXT_PUBLIC_API_BASE_URL;
  if (!base) throw new Error("NEXT_PUBLIC_API_BASE_URL is not configured.");
  const response = await fetch(`${base}/api/v1/profile/bootstrap`, {
    method: "POST", headers: { Authorization: `Bearer ${session.access_token}`, "Content-Type": "application/json" },
    body: JSON.stringify({ display_name: displayName }), cache: "no-store",
  });
  if (!response.ok) throw new Error("Account was created, but profile setup failed. Contact support before retrying.");
}
