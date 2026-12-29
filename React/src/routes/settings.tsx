import { createFileRoute } from "@tanstack/react-router";
import { useRelease, type Role } from "@/lib/release/store";

export const Route = createFileRoute("/settings")({ component: SettingsPage });

function SettingsPage() {
  const paused = useRelease((state) => state.paused);
  const setPaused = useRelease((state) => state.setPaused);
  const actingAs = useRelease((state) => state.actingAs);
  const setRole = useRelease((state) => state.setRole);
  const reset = useRelease((state) => state.reset);

  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm font-medium text-muted">Workspace</p>
        <h1 className="mt-1 text-3xl font-semibold text-navy">Settings</h1>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-muted">
          Meridian Ledger is a fictional pilot tenant. Reading the site does not grant a right to publish.
        </p>
      </header>

      <section className="rounded-card border border-line bg-surface p-5">
        <h2 className="text-lg font-semibold text-navy">Plan under test</h2>
        <p className="mt-2 text-sm leading-6">
          Growth · ₹2,999 a month, excluding tax. One site, four approved articles, daily checks on ten
          critical URLs. These are planning numbers, not a contract.
        </p>
      </section>

      <section className="rounded-card border border-line bg-surface p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-navy">Pause publishing</h2>
            <p className="mt-1 text-sm text-muted">
              Stops the write even when drafting still works. Already-live pages stay as they are.
            </p>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={paused}
            onClick={() => setPaused(!paused)}
            className={`inline-flex min-h-11 items-center rounded-full px-4 text-sm font-semibold ${
              paused ? "bg-danger text-on-danger" : "bg-teal text-on-teal"
            }`}
          >
            {paused ? "Paused" : "Publishing on"}
          </button>
        </div>
      </section>

      <section className="rounded-card border border-line bg-surface p-5">
        <h2 className="text-lg font-semibold text-navy">Acting as</h2>
        <p className="mt-1 text-sm text-muted">
          A local view of the role check. It is not an account sign-in.
        </p>
        <div className="mt-4 flex flex-wrap gap-2">
          {(["owner", "editor"] as Role[]).map((role) => (
            <button
              key={role}
              type="button"
              aria-pressed={actingAs === role}
              onClick={() => setRole(role)}
              className={`inline-flex min-h-11 items-center rounded-xl px-4 text-sm font-semibold ${
                actingAs === role ? "bg-navy text-on-navy" : "border border-line bg-surface"
              }`}
            >
              {role === "owner" ? "Owner" : "Editor"}
            </button>
          ))}
        </div>
      </section>

      <section className="rounded-card border border-line bg-surface p-5">
        <h2 className="text-lg font-semibold text-navy">People</h2>
        <ul className="mt-3 divide-y divide-line text-sm">
          <li className="flex justify-between py-3">
            <span>Asha Raman</span>
            <span className="text-muted">Owner</span>
          </li>
          <li className="flex justify-between py-3">
            <span>Dev Patel</span>
            <span className="text-muted">Editor</span>
          </li>
          <li className="flex justify-between py-3">
            <span>Support</span>
            <span className="text-muted">No standing access</span>
          </li>
        </ul>
      </section>

      <section className="rounded-card border border-line bg-surface p-5">
        <h2 className="text-lg font-semibold text-navy">Reset the demo</h2>
        <p className="mt-1 text-sm text-muted">Returns the fictional workspace to the review waiting on Today.</p>
        <button
          type="button"
          onClick={reset}
          className="mt-4 inline-flex min-h-11 items-center rounded-xl border border-line px-4 text-sm font-semibold"
        >
          Reset workspace
        </button>
      </section>
    </div>
  );
}
