import { createFileRoute, Link } from "@tanstack/react-router";
import * as Dialog from "@radix-ui/react-dialog";
import { useState } from "react";
import { StatePill } from "@/components/state-pill";
import { useRelease } from "@/lib/release/store";

export const Route = createFileRoute("/articles/$articleId")({ component: Review });

function Review() {
  const { articleId } = Route.useParams();
  const article = useRelease((state) => state.articles.find((item) => item.id === articleId));
  const facts = useRelease((state) => state.facts);
  const paused = useRelease((state) => state.paused);
  const actingAs = useRelease((state) => state.actingAs);
  const approve = useRelease((state) => state.approve);
  const schedule = useRelease((state) => state.schedule);
  const saveDraft = useRelease((state) => state.saveDraft);
  const publish = useRelease((state) => state.publish);
  const retireFact = useRelease((state) => state.retireFact);
  const [draft, setDraft] = useState(article?.body.at(-1) ?? "");
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState(false);

  if (!article) {
    return (
      <div className="rounded-card border border-line bg-surface p-6">
        <h1 className="text-2xl font-semibold text-navy">Article not in this workspace</h1>
        <Link to="/articles" className="mt-4 inline-flex min-h-11 items-center text-sm font-semibold text-teal">
          Back to articles
        </Link>
      </div>
    );
  }

  function report(result: { ok: true; note: string } | { ok: false; reason: string }) {
    if (result.ok) {
      setError(null);
      setNotice(result.note);
    } else {
      setNotice(null);
      setError(result.reason);
    }
  }

  return (
    <div className="space-y-6">
      <Link to="/articles" className="text-sm font-semibold text-teal">
        All articles
      </Link>
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <StatePill state={article.state} />
            <span className="text-xs text-muted">Revision {article.revision}</span>
            <span className="text-xs text-muted">Acting as {actingAs}</span>
          </div>
          <h1 className="mt-3 text-3xl font-semibold text-navy">{article.title}</h1>
          <p className="mt-2 text-sm text-muted">/{article.slug}</p>
        </div>
      </header>

      {article.blockedReason && (
        <p className="rounded-card border border-danger/30 bg-danger-bg px-4 py-3 text-sm text-danger">
          {article.blockedReason}
        </p>
      )}
      {error && (
        <p className="rounded-card border border-danger/30 bg-danger-bg px-4 py-3 text-sm text-danger" role="alert">
          {error}
        </p>
      )}
      {notice && (
        <p className="rounded-card border border-teal/30 bg-ok-bg px-4 py-3 text-sm text-teal" role="status">
          {notice}
        </p>
      )}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_18rem]">
        <div className="space-y-6">
          <article className="rounded-card border border-line bg-surface p-5 md:p-6">
            {article.body.map((paragraph) => (
              <p key={paragraph.slice(0, 24)} className="mt-4 text-sm leading-6 first:mt-0">
                {paragraph}
              </p>
            ))}
          </article>

          <section className="rounded-card border border-line bg-surface p-5">
            <h2 className="text-lg font-semibold text-navy">Claims in this revision</h2>
            <ul className="mt-4 space-y-3">
              {article.claims.map((claim) => {
                const fact = facts.find((item) => item.id === claim.factId);
                const held = fact && fact.state === "verified" && fact.version === claim.version;
                return (
                  <li key={claim.factId} className="border-l-2 border-line pl-3">
                    <p className="text-sm">{claim.text}</p>
                    <p className={`mt-1 text-xs font-medium ${held ? "text-teal" : "text-amber"}`}>
                      {held ? "Verified" : fact?.state === "retired" ? "Retired" : "Not eligible"} ·{" "}
                      {fact?.title}
                    </p>
                  </li>
                );
              })}
            </ul>
          </section>

          <section className="rounded-card border border-line bg-surface p-5">
            <h2 className="text-lg font-semibold text-navy">Save a new draft</h2>
            <p className="mt-1 text-sm text-muted">
              Editing the closing sentence clears the approval. Publish stays disabled until you approve again.
            </p>
            <label className="mt-4 block text-sm font-medium" htmlFor="draft">
              Closing paragraph
            </label>
            <textarea
              id="draft"
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              rows={4}
              className="mt-2 w-full rounded-xl border border-line bg-canvas px-3 py-3 text-sm"
            />
            <button
              type="button"
              className="mt-3 inline-flex min-h-11 items-center rounded-xl border border-line bg-surface px-4 text-sm font-semibold"
              onClick={() => report(saveDraft(article.id, draft))}
            >
              Save draft
            </button>
          </section>
        </div>

        <aside className="space-y-4">
          <section className="rounded-card border border-line bg-surface p-4">
            <h2 className="text-sm font-semibold text-navy">Destination</h2>
            <p className="mt-2 text-sm">{article.destination}</p>
            <p className="mt-2 text-xs text-muted">
              {article.live ? "Live" : "Not live"} · {article.indexed === false ? "Not indexed" : "Indexing unknown"}
            </p>
            {paused && <p className="mt-2 text-xs font-medium text-danger">Publishing is paused.</p>}
          </section>

          <section className="rounded-card border border-navy bg-navy p-4 text-on-navy">
            <p className="text-xs font-medium uppercase tracking-wide text-on-navy/70">Mobile preview</p>
            <p className="mt-3 font-display text-sm font-semibold">{article.title}</p>
            <p className="mt-2 text-xs leading-5 text-on-navy/85">{article.body[0]}</p>
          </section>

          <section className="rounded-card border border-line bg-surface p-4">
            <h2 className="text-sm font-semibold text-navy">Sources</h2>
            <ul className="mt-3 space-y-3">
              {facts
                .filter((fact) => article.claims.some((claim) => claim.factId === fact.id))
                .map((fact) => (
                  <li key={fact.id}>
                    <p className="text-sm font-medium">{fact.title}</p>
                    <p className="text-xs text-muted">
                      {fact.state} · v{fact.version} · {fact.source}
                    </p>
                    {fact.state === "verified" && fact.id === "fact-split" && (
                      <button
                        type="button"
                        className="mt-2 text-sm font-semibold text-danger"
                        onClick={() => report(retireFact(fact.id))}
                      >
                        Retire split allocation
                      </button>
                    )}
                  </li>
                ))}
            </ul>
          </section>

          <div className="flex flex-col gap-2">
            {(article.state === "checked" || article.state === "draft") && (
              <button
                type="button"
                className="inline-flex min-h-11 items-center justify-center rounded-xl bg-teal px-4 text-sm font-semibold text-on-teal"
                onClick={() => report(approve(article.id))}
              >
                Approve revision
              </button>
            )}
            {article.state === "approved" && (
              <button
                type="button"
                className="inline-flex min-h-11 items-center justify-center rounded-xl bg-teal px-4 text-sm font-semibold text-on-teal"
                onClick={() => report(schedule(article.id))}
              >
                Schedule
              </button>
            )}
            {article.state === "scheduled" && (
              <button
                type="button"
                className="inline-flex min-h-11 items-center justify-center rounded-xl bg-teal px-4 text-sm font-semibold text-on-teal disabled:opacity-50"
                disabled={paused}
                onClick={() => setOpen(true)}
              >
                Publish
              </button>
            )}
            {article.state === "live" && (
              <p className="text-sm text-teal">This revision is live. It is not marked indexed.</p>
            )}
          </div>
        </aside>
      </div>

      <Dialog.Root open={open} onOpenChange={setOpen}>
        <Dialog.Portal>
          <Dialog.Overlay className="overlay fixed inset-0" />
          <Dialog.Content className="fixed top-1/2 left-1/2 w-[min(100%-2rem,28rem)] -translate-x-1/2 -translate-y-1/2 rounded-card bg-surface p-6">
            <Dialog.Title className="font-display text-xl font-semibold text-navy">
              Publish this revision?
            </Dialog.Title>
            <Dialog.Description className="mt-2 text-sm leading-6 text-muted">
              Revision {article.bodyHash} goes to {article.destination}. Live and indexed are reported
              separately. Publishing again will not create a second post.
            </Dialog.Description>
            <div className="mt-6 flex flex-wrap justify-end gap-2">
              <Dialog.Close className="inline-flex min-h-11 items-center rounded-xl px-3 text-sm font-semibold">
                Cancel
              </Dialog.Close>
              <button
                type="button"
                className="inline-flex min-h-11 items-center rounded-xl bg-teal px-4 text-sm font-semibold text-on-teal"
                onClick={() => {
                  report(publish(article.id));
                  setOpen(false);
                }}
              >
                Publish
              </button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  );
}
