import { Link, useRouterState } from "@tanstack/react-router";
import {
  FileText,
  LayoutDashboard,
  LineChart,
  ScanSearch,
  Settings,
  Waypoints,
} from "lucide-react";
import type { ReactNode } from "react";

const NAV = [
  { href: "/", label: "Today", icon: LayoutDashboard },
  { href: "/articles", label: "Articles", icon: FileText },
  { href: "/checks", label: "Site checks", icon: ScanSearch },
  { href: "/results", label: "Results", icon: LineChart },
  { href: "/operations", label: "Operations", icon: Waypoints },
  { href: "/settings", label: "Settings", icon: Settings },
] as const;

function active(path: string, href: string): boolean {
  if (href === "/") return path === "/";
  return path === href || path.startsWith(`${href}/`);
}

export function AppShell({ children }: { children: ReactNode }) {
  const path = useRouterState({ select: (state) => state.location.pathname });

  return (
    <div className="min-h-screen bg-canvas text-ink md:grid md:grid-cols-[15.5rem_minmax(0,1fr)]">
      <aside className="hidden md:flex md:flex-col bg-navy text-on-navy">
        <div className="px-5 pt-7 pb-6">
          <p className="font-display text-lg font-semibold tracking-tight">Release SEO</p>
          <p className="mt-1 text-sm text-on-navy/80">India workspace</p>
        </div>
        <nav className="flex flex-col gap-1 px-3" aria-label="Primary">
          {NAV.map((item) => {
            const on = active(path, item.href);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                to={item.href}
                aria-current={on ? "page" : undefined}
                className={`flex min-h-11 items-center gap-3 rounded-xl px-3 text-sm font-medium ${
                  on ? "bg-teal text-on-teal" : "text-on-navy hover:bg-white/10"
                }`}
              >
                <Icon aria-hidden className="size-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>
        <p className="mt-auto px-5 py-6 text-xs leading-5 text-on-navy/70">
          Illustrative data. No customer site is connected.
        </p>
      </aside>

      <div className="min-w-0">
        <header className="sticky top-0 z-20 border-b border-line bg-navy text-on-navy md:hidden">
          <div className="flex items-center justify-between px-4 py-3">
            <p className="font-display text-base font-semibold">Release SEO</p>
            <p className="text-xs text-on-navy/80">India</p>
          </div>
          <nav className="flex gap-2 overflow-x-auto px-3 pb-3" aria-label="Primary">
            {NAV.map((item) => {
              const on = active(path, item.href);
              return (
                <Link
                  key={item.href}
                  to={item.href}
                  aria-current={on ? "page" : undefined}
                  className={`shrink-0 rounded-full px-3 py-2 text-sm font-medium ${
                    on ? "bg-teal text-on-teal" : "bg-white/10 text-on-navy"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </header>
        <main className="mx-auto w-full max-w-6xl px-4 py-6 md:px-10 md:py-8">{children}</main>
      </div>
    </div>
  );
}
