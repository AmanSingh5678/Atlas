"use client";

import { useQuery } from "@tanstack/react-query";
import { BarChart3, FolderKanban, LogOut, MessageSquare, Sparkles } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ReactNode, useEffect } from "react";

import { getMe } from "@/lib/api";
import { clearTokens, hasSession } from "@/lib/auth";
import { useAppStore } from "@/store/useAppStore";

export default function DashboardLayout({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { activeOrganizationId, setActiveOrganizationId } = useAppStore();

  useEffect(() => {
    if (!hasSession()) {
      router.replace("/login");
    }
  }, [router]);

  const { data: user, isLoading, isError } = useQuery({
    queryKey: ["me"],
    queryFn: getMe,
    retry: false,
  });

  useEffect(() => {
    if (isError) {
      clearTokens();
      router.replace("/login");
    }
  }, [isError, router]);

  useEffect(() => {
    if (user && !activeOrganizationId && user.memberships.length > 0) {
      setActiveOrganizationId(user.memberships[0].organization_id);
    }
  }, [user, activeOrganizationId, setActiveOrganizationId]);

  function handleLogout() {
    clearTokens();
    router.push("/login");
  }

  if (isLoading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-zinc-950 text-sm text-zinc-400">
        Loading workspace...
      </div>
    );
  }

  const navItems = [
    { href: "/dashboard", label: "Workspaces & Projects", icon: FolderKanban },
    { href: "/chat", label: "Chat (Phase 1)", icon: MessageSquare },
    { href: "/analytics", label: "Analytics (Phase 4)", icon: BarChart3 },
  ];

  return (
    <div className="flex min-h-screen bg-zinc-950 text-zinc-100">
      <aside className="flex w-64 flex-col border-r border-zinc-800 bg-zinc-900/40 p-4">
        <Link href="/dashboard" className="mb-6 flex items-center gap-2 px-2">
          <Sparkles className="h-5 w-5 text-indigo-400" />
          <span className="text-lg font-bold tracking-tight">Atlas</span>
        </Link>

        <nav className="flex-1 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
                  active
                    ? "bg-indigo-600/20 text-indigo-300"
                    : "text-zinc-400 hover:bg-zinc-800/60 hover:text-zinc-100"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-zinc-800 pt-4">
          <div className="mb-3 px-2">
            <p className="truncate text-sm font-medium text-zinc-200">{user.full_name}</p>
            <p className="truncate text-xs text-zinc-500">{user.email}</p>
          </div>
          <button
            onClick={handleLogout}
            className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-zinc-400 transition hover:bg-zinc-800 hover:text-zinc-100"
          >
            <LogOut className="h-4 w-4" />
            Sign Out
          </button>
        </div>
      </aside>

      <main className="flex-1 overflow-y-auto p-8">{children}</main>
    </div>
  );
}
