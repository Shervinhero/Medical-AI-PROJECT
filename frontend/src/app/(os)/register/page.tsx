"use client";

import PageHeader from "@/components/shell/page-header";
import Card from "@/components/ui/card";
import Button from "@/components/ui/button";
import { ApiError } from "@/lib/api";
import { registerUser } from "@/lib/auth";
import { useAuth } from "@/providers/auth-provider";
import { motion } from "framer-motion";
import { UserPlus } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";

export default function RegisterPage() {
  const router = useRouter();
  const { login, user, loading } = useAuth();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!loading && user) router.replace("/dashboard");
  }, [loading, user, router]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await registerUser({
        email,
        password,
        full_name: fullName,
      });
      login(res.access_token, res.user);
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Registration failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="p-6 lg:p-10 max-w-md mx-auto">
      <PageHeader
        badge="New clinician"
        title="Create account"
        subtitle="Register once — your profile and lab history persist in the database."
      />

      <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}>
        <Card className="p-8">
          <form onSubmit={(e) => void onSubmit(e)} className="space-y-4">
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-slate-500">
                Full name
              </span>
              <input
                type="text"
                required
                autoComplete="name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="mt-1.5 w-full rounded-2xl bg-white/5 border border-white/10 px-4 py-3 text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-cyan-500/40"
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-slate-500">Email</span>
              <input
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1.5 w-full rounded-2xl bg-white/5 border border-white/10 px-4 py-3 text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-cyan-500/40"
              />
            </label>
            <label className="block">
              <span className="text-xs uppercase tracking-widest text-slate-500">
                Password (8+ chars, letter + number)
              </span>
              <input
                type="password"
                required
                minLength={8}
                autoComplete="new-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1.5 w-full rounded-2xl bg-white/5 border border-white/10 px-4 py-3 text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-cyan-500/40"
              />
            </label>

            {error ? (
              <div className="text-sm text-red-200 bg-red-500/10 ring-1 ring-red-500/20 rounded-2xl p-3">
                {error}
              </div>
            ) : null}

            <Button type="submit" className="w-full" loading={submitting}>
              <UserPlus className="h-4 w-4" />
              Register
            </Button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-400">
            Already have an account?{" "}
            <Link href="/login" className="text-cyan-300 hover:text-cyan-200">
              Sign in
            </Link>
          </p>
        </Card>
      </motion.div>
    </section>
  );
}
