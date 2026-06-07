"use client";

import PageHeader from "@/components/shell/page-header";
import Card from "@/components/ui/card";
import Button from "@/components/ui/button";
import { ApiError } from "@/lib/api";
import { loginUser } from "@/lib/auth";
import { useAuth } from "@/providers/auth-provider";
import { motion } from "framer-motion";
import { LogIn, Shield } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";

export default function LoginPage() {
  const router = useRouter();
  const { login, user, loading } = useAuth();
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
      const res = await loginUser({ email, password });
      login(res.access_token, res.user);
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Login failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="p-6 lg:p-10 max-w-md mx-auto">
      <PageHeader
        badge="Secure access"
        title="Sign in"
        subtitle="Your account is stored in PostgreSQL. Lab reports you upload are linked to your user."
      />

      <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}>
        <Card className="p-8">
          <div className="flex items-center gap-3 mb-6">
            <div className="p-3 rounded-2xl bg-cyan-500/15 ring-1 ring-cyan-500/20">
              <Shield className="h-6 w-6 text-cyan-200" />
            </div>
            <div className="text-sm text-slate-300">Clinical platform credentials</div>
          </div>

          <form onSubmit={(e) => void onSubmit(e)} className="space-y-4">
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
              <span className="text-xs uppercase tracking-widest text-slate-500">Password</span>
              <input
                type="password"
                required
                autoComplete="current-password"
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
              <LogIn className="h-4 w-4" />
              Sign in
            </Button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-400">
            No account?{" "}
            <Link href="/register" className="text-cyan-300 hover:text-cyan-200">
              Create one
            </Link>
          </p>
        </Card>
      </motion.div>
    </section>
  );
}
