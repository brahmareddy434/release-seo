import { createFileRoute } from "@tanstack/react-router";
import { useRelease } from "@/lib/release/store";

export const Route = createFileRoute("/checks")({ component: Checks });

const TONE = {
  ok: "bg-ok-bg text-teal",
  urgent: "bg-danger-bg text-danger",
  advisory: "bg-amber-bg text-amber",
} as const;

function Checks() {
  const findings = useRelease((state) => state.findings);
  const lastChecked = useRelease((state) => state.lastChecked);
  const runCheck = useRelease((state) => state.runCheck);
  const breakDemo = useRelease((state) => state.breakDemo);
  const restoreDemo = useRelease((state) => state.restoreDemo);
  const broken = findings.some((item) => item.severity === "urgent");

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-muted">After a release</p>
          <h1 className="mt-1 text-3xl font-semibold text-navy">Site checks</h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-muted">
            Last checked {lastChecked}. An urgent finding is confirmed twice before anyone is paged.
            An intentional noindex is never removed automatically.
          </p>
        </div>
        <button
          type="button"
          onClick={runCheck}
          className="inline-flex min-h-11 items-center rounded-xl bg-teal px-4 text-sm font-semibold text-on-teal"
        >
          Run release check
        </button>
      </header>

      <ul className="space-y-3">
        {findings.map((finding) => (
          <li key={finding.id} className="rounded-card border border-line bg-surface p-5">
            <div className="flex flex-wrap items-center gap-2">
              <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${TONE[finding.severity]}`}>
                {finding.severity === "ok" ? "Healthy" : finding.severity === "urgent" ? "Urgent" : "Advisory"}
              </span>
              <span className="text-xs text-muted">{finding.owner}</span>
            </div>
            <h2 className="mt-3 text-lg font-semibold text-navy">{finding.title}</h2>
            <p className="mt-2 text-sm leading-6">{finding.detail}</p>
          </li>
        ))}
      </ul>

      <section className="rounded-card border border-line bg-surface p-5">
        <h2 className="text-lg font-semibold text-navy">Rehearse a failure</h2>
        <p className="mt-2 text-sm leading-6 text-muted">
          This does not touch a real site. It shows the alert an owner would get if the demo step broke,
          and the confirmation required before the incident closes.
        </p>
        <div className="mt-4 flex flex-wrap gap-2">
          <button
            type="button"
            onClick={breakDemo}
            className="inline-flex min-h-11 items-center rounded-xl border border-line px-4 text-sm font-semibold"
          >
            Simulate a broken demo
          </button>
          <button
            type="button"
            onClick={restoreDemo}
            disabled={!broken}
            className="inline-flex min-h-11 items-center rounded-xl border border-line px-4 text-sm font-semibold disabled:opacity-50"
          >
            Confirm recovery
          </button>
        </div>
      </section>
    </div>
  );
}
