"use client";

import { useAuth } from "@/providers/auth-provider";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";

// Pages reachable without a session.
const PUBLIC_PATHS = new Set(["/login", "/register"]);

/**
 * Client-side auth guard: unauthenticated users are redirected to /login for
 * any non-public page. Backend routes are the real security boundary (they now
 * require a bearer token); this just avoids rendering broken/401 pages.
 */
export default function RouteGuard({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  const pathname = usePathname();
  const router = useRouter();

  const isPublic = PUBLIC_PATHS.has(pathname);

  useEffect(() => {
    if (!loading && !user && !isPublic) {
      router.replace("/login");
    }
  }, [loading, user, isPublic, router]);

  if (loading) return null;
  if (!user && !isPublic) return null;

  return <>{children}</>;
}
