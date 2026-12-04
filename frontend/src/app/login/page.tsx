"use client";

import Link from "next/link";
import { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Brand } from "@/components/brand";
import { createClient } from "@/lib/supabase-browser";

export default function LoginPage() {
  return (
    <Suspense
      fallback={
        <main className="grid min-h-screen place-items-center px-5 py-12">
          <p className="text-sm text-slate-500">Loading sign-in page...</p>
        </main>
      }
    >
      <LoginForm />
    </Suspense>
  );
}

function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");

    try {
      const { error } = await createClient().auth.signInWithPassword({
        email,
        password,
      });

      if (error) throw error;

      router.replace(params.get("next") || "/dashboard");
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to sign in.");
    } finally {
      setBusy(false);
    }
  }

  async function reset() {
    if (!email) {
      setError("Enter your email address first.");
      return;
    }

    setError("");
    const { error } = await createClient().auth.resetPasswordForEmail(email, {
      redirectTo: `${window.location.origin}/auth/callback?next=/reset-password`,
    });

    setError(
      error?.message ||
        "If this email is registered, a password reset link has been sent."
    );
  }

  return (
    <main className="grid min-h-screen place-items-center px-5 py-12">
      <div className="w-full max-w-md rounded-3xl border border-line bg-white p-8 shadow-soft">
        <Brand />
        <h1 className="mt-8 text-2xl font-bold">Welcome back</h1>
        <p className="mt-2 text-sm text-slate-500">
          Sign in securely to your DocuMind AI account.
        </p>

        <form className="mt-7 space-y-4" onSubmit={submit}>
          <label className="block text-sm font-semibold">
            Email address
            <input
              required
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-2 w-full rounded-xl border border-line px-4 py-3"
            />
          </label>

          <label className="block text-sm font-semibold">
            Password
            <input
              required
              minLength={8}
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-2 w-full rounded-xl border border-line px-4 py-3"
            />
          </label>

          <button
            disabled={busy}
            className="w-full rounded-xl bg-ink px-4 py-3 font-semibold text-white disabled:opacity-60"
          >
            {busy ? "Signing in..." : "Log in"}
          </button>
        </form>

        <button
          type="button"
          onClick={reset}
          className="mt-4 text-sm font-semibold text-teal"
        >
          Forgot password?
        </button>

        {error && (
          <p role="status" className="mt-4 rounded-xl bg-slate-100 p-3 text-sm">
            {error}
          </p>
        )}

        <p className="mt-6 text-sm text-slate-600">
          New to DocuMind AI?{" "}
          <Link className="font-semibold text-teal" href="/register">
            Create an account
          </Link>
        </p>

        <Link className="mt-5 inline-block text-sm text-slate-500" href="/">
          Back to home
        </Link>
      </div>
    </main>
  );
}
