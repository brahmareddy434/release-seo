import { createFileRoute } from "@tanstack/react-router";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export const Route = createFileRoute("/results")({ component: Results });

const WEEKS = [
  { week: "Wk 1", demos: 4, qualified: 1 },
  { week: "Wk 2", demos: 5, qualified: 2 },
  { week: "Wk 3", demos: 6, qualified: 2 },
  { week: "Wk 4", demos: 5, qualified: 3 },
];

function Results() {
  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm font-medium text-muted">Illustrative month · not a live account</p>
        <h1 className="mt-1 text-3xl font-semibold text-navy">Results</h1>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-muted">
          Qualified organic demos are the outcome that matters. Rank estimates are not shown,
          because this workspace does not have them.
        </p>
      </header>

      <dl className="grid gap-3 sm:grid-cols-3">
        {[
          ["Organic visits", "1,000"],
          ["Demos", "20"],
          ["Qualified", "8"],
        ].map(([label, value]) => (
          <div key={label} className="rounded-card border border-line bg-surface p-5">
            <dt className="text-sm text-muted">{label}</dt>
            <dd className="mt-2 font-display text-3xl font-semibold text-navy tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>

      <section className="rounded-card border border-line bg-surface p-5">
        <h2 className="text-lg font-semibold text-navy">Qualified demos by week</h2>
        <p className="mt-1 text-sm text-muted">
          20 demos from 1,000 visits is 2%. If 8 qualify, the qualified rate is 0.8%. Both numbers stay visible.
        </p>
        <div className="mt-4 h-56">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={WEEKS} barGap={4}>
              <XAxis dataKey="week" tick={{ fill: "var(--color-muted)", fontSize: 12 }} axisLine={false} tickLine={false} />
              <YAxis allowDecimals={false} tick={{ fill: "var(--color-muted)", fontSize: 12 }} axisLine={false} tickLine={false} width={28} />
              <Tooltip
                cursor={{ fill: "var(--color-soft)" }}
                contentStyle={{
                  background: "var(--color-surface)",
                  border: "1px solid var(--color-line)",
                  borderRadius: 12,
                  fontSize: 12,
                }}
              />
              <Bar dataKey="demos" fill="var(--color-line)" radius={[6, 6, 0, 0]} />
              <Bar dataKey="qualified" fill="var(--color-teal)" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <p className="text-xs text-muted">Grey bars are demos. Teal bars are qualified demos.</p>
      </section>
    </div>
  );
}
