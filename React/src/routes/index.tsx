import { createFileRoute, Link } from "@tanstack/react-router";
import { useRelease, verifiedCount } from "@/lib/release/store";

export const Route = createFileRoute("/")({ component: Today });

function Today() {
  const article = useRelease((state) => state.articles[0]);
  const facts = useRelease((state) => state.facts);
  const remindLater = useRelease((state) => state.remindLater);
  const remind = useRelease((state) => state.remind);
  const lastChecked = useRelease((state) => state.lastChecked);
  const demo = useRelease((state) => state.findings.find((item) => item.id === "find-demo"));
  const verified = verifiedCount(facts);
  const waiting = article.state === "checked" || article.state === "approved" || article.state === "scheduled";

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-muted">Demo workspace · India</p>
          <h1 className="mt-1 text-3xl font-semibold text-navy">Today</h1>
        </div>
        <p className="text-sm text-muted">Meridian Ledger · steel billing, fictional</p>
      </header>

      {!remindLater && waiting && (
        <section className="rounded-card border border-line bg-surface p-5 md:p-6">
          <p className="text-sm font-medium text-amber">One article needs your review</p>
          <h2 className="mt-2 text-xl font-semibold text-navy">{article.title}</h2>
          <p className="mt-2 text-sm text-muted">
            {verified} facts verified · No changes are live
          </p>
          <div className="mt-5 flex flex-wrap items-center gap-3">
            <Link
              to="/articles/$articleId"
              params={{ articleId: article.id }}
              className="inline-flex min-h-11 items-center rounded-xl bg-teal px-4 text-sm font-semibold text-on-teal"
            >
              Review article
            </Link>
            <button
              type="button"
              onClick={remind}
              className="inline-flex min-h-11 items-center rounded-xl px-3 text-sm font-medium text-ink"
            >
              Remind me later
            </button>
          </div>
        </section>
      )}

      {article.state === "live" && (
        <section className="rounded-card border border-line bg-surface p-5 md:p-6">
          <p className="text-sm font-medium text-teal">Published</p>
          <h2 className="mt-2 text-xl font-semibold text-navy">{article.title}</h2>
          <p className="mt-2 text-sm text-muted">
            The page is live. Indexing has not been confirmed, and that is a different result.
          </p>
          <Link
            to="/articles/$articleId"
            params={{ articleId: article.id }}
            className="mt-5 inline-flex min-h-11 items-center text-sm font-semibold text-teal"
          >
            View the revision
          </Link>
        </section>
      )}

      {article.state === "blocked" && (
        <section className="rounded-card border border-danger/30 bg-danger-bg p-5 md:p-6">
          <p className="text-sm font-semibold text-danger">Publication blocked</p>
          <h2 className="mt-2 text-xl font-semibold text-navy">{article.title}</h2>
          <p className="mt-2 text-sm text-ink">{article.blockedReason}</p>
          <Link
            to="/articles/$articleId"
            params={{ articleId: article.id }}
            className="mt-4 inline-flex min-h-11 items-center text-sm font-semibold text-danger"
          >
            See the affected sentences
          </Link>
        </section>
      )}

      <section className="rounded-card border border-line bg-surface p-5 md:p-6">
        <h2 className="text-lg font-semibold text-navy">{demo?.title ?? "Demo form"}</h2>
        <p className="mt-2 text-sm text-muted">
          Last checked {lastChecked} ·{" "}
          <Link to="/checks" className="font-semibold text-teal">
            View test history
          </Link>
        </p>
        <p className="mt-3 text-sm leading-6 text-ink">{demo?.detail}</p>
      </section>
    </div>
  );
}
