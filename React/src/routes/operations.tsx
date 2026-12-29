import { createFileRoute } from "@tanstack/react-router";
import { useRelease } from "@/lib/release/store";

export const Route = createFileRoute("/operations")({ component: Operations });

const STEPS = [
  ["Identity", "Confirms the actor is an owner or reviewer for this tenant."],
  ["Editorial", "Checks the approved hash and that every claim still matches a fact version."],
  ["Delivery", "Writes once per operation key. A lost response is reconciled, not repeated."],
  ["Billing", "Reserves a unit before the write and settles it once."],
  ["Monitoring", "Records that the URL is live. Indexing stays unknown until search data says otherwise."],
];

function Operations() {
  const spans = useRelease((state) => state.spans);
  const events = useRelease((state) => state.events);
  const paused = useRelease((state) => state.paused);

  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm font-medium text-muted">Trace and outbox</p>
        <h1 className="mt-1 text-3xl font-semibold text-navy">Operations</h1>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-muted">
          Publish walks the same services as the platform: one trace, one outbox event per committed
          change, and a pause that still holds if generation is unavailable.
          {paused ? " Publishing is paused right now." : ""}
        </p>
      </header>

      <section className="rounded-card border border-line bg-surface p-5">
        <h2 className="text-lg font-semibold text-navy">Service boundary</h2>
        <ol className="mt-4 space-y-3">
          {STEPS.map(([name, detail], index) => (
            <li key={name} className="grid grid-cols-[2rem_minmax(0,1fr)] gap-3">
              <span className="font-display text-sm font-semibold text-teal tabular-nums">
                {String(index + 1).padStart(2, "0")}
              </span>
              <div>
                <p className="text-sm font-semibold">{name}</p>
                <p className="text-sm text-muted">{detail}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <section className="rounded-card border border-line bg-surface p-5">
        <h2 className="text-lg font-semibold text-navy">Latest trace</h2>
        {spans.length === 0 ? (
          <p className="mt-3 text-sm text-muted">Publish an article or run a site check to record a trace.</p>
        ) : (
          <ul className="mt-4 space-y-2">
            {spans.slice(0, 8).map((span) => (
              <li
                key={span.id}
                className="flex flex-wrap items-baseline gap-x-3 gap-y-1 text-sm"
                style={{ paddingLeft: `${span.depth * 16}px` }}
              >
                <span className="w-24 shrink-0 font-medium text-teal">{span.service}</span>
                <span>{span.name}</span>
                <span className="text-xs text-muted">{span.traceId}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="rounded-card border border-line bg-surface p-5">
        <h2 className="text-lg font-semibold text-navy">Committed events</h2>
        {events.length === 0 ? (
          <p className="mt-3 text-sm text-muted">No outbox events yet. Approvals and pauses show up here.</p>
        ) : (
          <ul className="mt-4 divide-y divide-line">
            {events.map((event) => (
              <li key={event.id} className="py-3">
                <p className="text-sm font-semibold">{event.type}</p>
                <p className="text-sm text-muted">{event.detail}</p>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
