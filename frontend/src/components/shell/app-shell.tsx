"use client";

import Navbar from "@/components/navbar/navbar";
import Sidebar from "@/components/sidebar/sidebar";
import AmbientBackground from "@/components/shell/ambient-background";
import RouteGuard from "@/components/shell/route-guard";
import { AuthProvider } from "@/providers/auth-provider";
import { ReportsProvider } from "@/providers/reports-provider";

export default function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <AuthProvider>
    <ReportsProvider autoRefreshMs={12_000}>
      <div className="relative min-h-screen flex">
        <AmbientBackground />
        <Sidebar />
        <div className="flex-1 min-w-0 flex flex-col">
          <Navbar />
          <div className="flex-1 relative">
            <RouteGuard>{children}</RouteGuard>
          </div>
        </div>
      </div>
    </ReportsProvider>
    </AuthProvider>
  );
}
