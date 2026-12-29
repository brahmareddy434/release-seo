import type { ArticleState } from "@/lib/release/store";

const COPY: Record<ArticleState, { label: string; tone: string }> = {
  draft: { label: "Draft", tone: "bg-soft text-ink" },
  checked: { label: "Needs review", tone: "bg-amber-bg text-amber" },
  approved: { label: "Approved", tone: "bg-ok-bg text-teal" },
  scheduled: { label: "Scheduled", tone: "bg-ok-bg text-teal" },
  publishing: { label: "Publishing", tone: "bg-amber-bg text-amber" },
  verifying: { label: "Verifying", tone: "bg-amber-bg text-amber" },
  live: { label: "Live", tone: "bg-teal text-on-teal" },
  blocked: { label: "Blocked", tone: "bg-danger-bg text-danger" },
  failed: { label: "Failed", tone: "bg-danger-bg text-danger" },
};

export function StatePill({ state }: { state: ArticleState }) {
  const item = COPY[state];
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold ${item.tone}`}>
      {item.label}
    </span>
  );
}
