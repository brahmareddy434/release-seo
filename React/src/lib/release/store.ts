import { create } from "zustand";
import { persist } from "zustand/middleware";

export type FactState = "verified" | "draft" | "retired";
export type ArticleState =
  | "draft"
  | "checked"
  | "approved"
  | "scheduled"
  | "publishing"
  | "verifying"
  | "live"
  | "blocked"
  | "failed";

export type Fact = {
  id: string;
  title: string;
  state: FactState;
  version: number;
  source: string;
};

export type Claim = { factId: string; version: number; text: string };

export type Article = {
  id: string;
  title: string;
  slug: string;
  body: string[];
  state: ArticleState;
  revision: number;
  bodyHash: string;
  approvedHash: string | null;
  claims: Claim[];
  blockedReason: string;
  destination: string;
  live: boolean;
  indexed: boolean | null;
};

export type Finding = {
  id: string;
  severity: "ok" | "urgent" | "advisory";
  title: string;
  detail: string;
  owner: string;
};

export type Span = {
  id: string;
  traceId: string;
  service: string;
  name: string;
  status: "ok" | "error";
  depth: number;
};

export type LedgerEvent = {
  id: string;
  type: string;
  detail: string;
};

export type Role = "owner" | "editor";

type Result = { ok: true; note: string } | { ok: false; reason: string };

type Data = {
  paused: boolean;
  actingAs: Role;
  remindLater: boolean;
  lastChecked: string;
  articles: Article[];
  facts: Fact[];
  findings: Finding[];
  spans: Span[];
  events: LedgerEvent[];
  writes: Record<string, string>;
};

type Actions = {
  setPaused: (paused: boolean) => void;
  setRole: (role: Role) => void;
  remind: () => void;
  approve: (id: string) => Result;
  schedule: (id: string) => Result;
  saveDraft: (id: string, paragraph: string) => Result;
  publish: (id: string) => Result;
  retireFact: (factId: string) => Result;
  runCheck: () => void;
  breakDemo: () => void;
  restoreDemo: () => void;
  reset: () => void;
};

export type ReleaseState = Data & Actions;

function hash(text: string): string {
  let h = 2166136261;
  for (let i = 0; i < text.length; i += 1) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return (h >>> 0).toString(16).padStart(8, "0");
}

function articleHash(body: string[]): string {
  return hash(body.join("\n"));
}

let seq = 0;
function nid(prefix: string): string {
  seq += 1;
  return `${prefix}-${seq}`;
}

const BODY = [
  "A contractor pays ₹30,000 against two deliveries. Your records show ₹40,000 due on the school site and ₹25,000 on the warehouse site. You know the total outstanding is ₹35,000. But which site still owes it?",
  "First, check whether the remittance names an invoice. If the contractor confirms ₹20,000 for the school and ₹10,000 for the warehouse, record two allocations against the same payment reference. The school now owes ₹20,000 and the warehouse owes ₹15,000. Check that these add up to the contractor balance.",
  "If the payment has no allocation instructions, keep it unallocated until you confirm how it should be applied. A guessed allocation could prompt a collection call for an invoice the customer intended to settle.",
  "Before sending a statement, check the opening amount, deliveries, returns, allocated payments and remaining balance for each site. Ask for a demo using a sample two-site ledger if you want to see the reconciliation in practice.",
];

function seed(): Data {
  const facts: Fact[] = [
    {
      id: "fact-sites",
      title: "Outstanding balance is kept per site",
      state: "verified",
      version: 1,
      source: "Owner-approved ledger walkthrough",
    },
    {
      id: "fact-split",
      title: "One receipt can be split across two sites",
      state: "verified",
      version: 1,
      source: "Payment allocation guide, confirmed by the owner",
    },
    {
      id: "fact-statement",
      title: "A statement lists opening, deliveries, returns and balance",
      state: "verified",
      version: 1,
      source: "Statement checklist in the public help centre",
    },
    {
      id: "fact-dispatch",
      title: "Partial dispatch reconciliation",
      state: "draft",
      version: 1,
      source: "No approved source yet",
    },
  ];
  const primary: Article = {
    id: "art-balances",
    title: "How to track outstanding balances across two sites",
    slug: "guides/contractor-site-balances",
    body: BODY,
    state: "checked",
    revision: 3,
    bodyHash: articleHash(BODY),
    approvedHash: null,
    claims: [
      {
        factId: "fact-sites",
        version: 1,
        text: "Records show a separate balance for each site.",
      },
      {
        factId: "fact-split",
        version: 1,
        text: "Two allocations can share one payment reference.",
      },
      {
        factId: "fact-statement",
        version: 1,
        text: "Send a statement only after the site balances add up.",
      },
    ],
    blockedReason: "",
    destination: "WordPress draft on ledger.example",
    live: false,
    indexed: null,
  };
  const waiting: Article = {
    id: "art-dispatch",
    title: "How to reconcile a partial dispatch",
    slug: "guides/partial-dispatch",
    body: [
      "This topic is waiting on an approved source. It will not be scheduled.",
    ],
    state: "blocked",
    revision: 1,
    bodyHash: articleHash(["This topic is waiting on an approved source. It will not be scheduled."]),
    approvedHash: null,
    claims: [
      {
        factId: "fact-dispatch",
        version: 1,
        text: "Partial dispatches can be reconciled in the product.",
      },
    ],
    blockedReason: "The supporting fact is still a draft. Publishing is blocked.",
    destination: "Not selected",
    live: false,
    indexed: null,
  };
  return {
    paused: false,
    actingAs: "owner",
    remindLater: false,
    lastChecked: "12 minutes ago",
    articles: [primary, waiting],
    facts,
    findings: [
      {
        id: "find-demo",
        severity: "ok",
        title: "Your demo form is working",
        detail: "Home → pricing → demo returned a confirmation. Last two checks agreed.",
        owner: "Release check",
      },
      {
        id: "find-canonical",
        severity: "ok",
        title: "Titles and canonical links match",
        detail: "Priority pages still point at themselves. No unexpected noindex.",
        owner: "Release check",
      },
    ],
    spans: [],
    events: [],
    writes: {},
  };
}

function replaceArticle(articles: Article[], next: Article): Article[] {
  return articles.map((article) => (article.id === next.id ? next : article));
}

function claimsHold(article: Article, facts: Fact[]): string | null {
  for (const claim of article.claims) {
    const fact = facts.find((item) => item.id === claim.factId);
    if (!fact || fact.state !== "verified" || fact.version !== claim.version) {
      return `“${claim.text}” is not backed by a current verified fact.`;
    }
  }
  return null;
}

export const useRelease = create<ReleaseState>()(
  persist(
    (set, get) => ({
      ...seed(),
      setPaused: (paused) =>
        set((state) => ({
          paused,
          events: [
            {
              id: nid("evt"),
              type: paused ? "PublishingPaused" : "PublishingResumed",
              detail: paused
                ? "Global pause. The delivery service will refuse the next write."
                : "Pause lifted. New writes are allowed again.",
            },
            ...state.events,
          ].slice(0, 12),
        })),
      setRole: (actingAs) => set({ actingAs }),
      remind: () => set({ remindLater: true }),
      approve: (id) => {
        const state = get();
        const article = state.articles.find((item) => item.id === id);
        if (!article) return { ok: false, reason: "Article not found." };
        if (state.actingAs !== "owner") {
          return { ok: false, reason: "Editors propose changes. An owner approves this revision." };
        }
        if (article.state !== "checked" && article.state !== "draft") {
          return { ok: false, reason: "This revision is not waiting for approval." };
        }
        const problem = claimsHold(article, state.facts);
        if (problem) return { ok: false, reason: problem };
        set({
          articles: replaceArticle(state.articles, {
            ...article,
            state: "approved",
            approvedHash: article.bodyHash,
          }),
          events: [
            {
              id: nid("evt"),
              type: "RevisionApproved",
              detail: `Approved ${article.bodyHash} for ${article.slug}.`,
            },
            ...state.events,
          ].slice(0, 12),
        });
        return { ok: true, note: "Approved. Nothing is live yet." };
      },
      schedule: (id) => {
        const state = get();
        const article = state.articles.find((item) => item.id === id);
        if (!article) return { ok: false, reason: "Article not found." };
        if (article.state !== "approved" || article.approvedHash !== article.bodyHash) {
          return { ok: false, reason: "Schedule only the revision you just approved." };
        }
        set({
          articles: replaceArticle(state.articles, { ...article, state: "scheduled" }),
        });
        return { ok: true, note: "Scheduled. Publish is still a separate step." };
      },
      saveDraft: (id, paragraph) => {
        const state = get();
        const article = state.articles.find((item) => item.id === id);
        if (!article) return { ok: false, reason: "Article not found." };
        const text = paragraph.trim();
        if (!text) return { ok: false, reason: "Write the sentence you want to keep." };
        const body = [...article.body.slice(0, -1), text];
        const bodyHash = articleHash(body);
        set({
          articles: replaceArticle(state.articles, {
            ...article,
            body,
            bodyHash,
            revision: article.revision + 1,
            state: "draft",
            approvedHash: null,
            live: false,
            indexed: null,
            blockedReason: "",
          }),
          events: [
            {
              id: nid("evt"),
              type: "RevisionCreated",
              detail: `Revision ${article.revision + 1} replaced the approval.`,
            },
            ...state.events,
          ].slice(0, 12),
        });
        return { ok: true, note: "Saved as a new draft. The previous approval no longer applies." };
      },
      publish: (id) => {
        const state = get();
        const article = state.articles.find((item) => item.id === id);
        if (!article) return { ok: false, reason: "Article not found." };
        if (state.actingAs !== "owner") {
          return {
            ok: false,
            reason: "Editors cannot publish. Switch back to the owner to continue.",
          };
        }
        if (state.paused) {
          return {
            ok: false,
            reason: "Publishing is paused. The CMS was not called.",
          };
        }
        if (article.state !== "scheduled") {
          return { ok: false, reason: "Approve and schedule this revision before publishing." };
        }
        const problem = claimsHold(article, state.facts);
        if (problem) return { ok: false, reason: problem };
        const prior = state.writes[`${id}:${article.bodyHash}`];
        const traceId = prior ?? nid("trace");
        const spans: Span[] = prior
          ? state.spans
          : [
              ...[
                ["gateway", "publication.saga", 0],
                ["editorial", "reserve approval", 1],
                ["delivery", "publish once", 1],
                ["delivery", "verify url", 1],
                ["billing", "settle usage", 1],
                ["monitoring", "note live, not indexed", 1],
              ].map(([service, name, depth]) => ({
                id: nid("span"),
                traceId,
                service: String(service),
                name: String(name),
                status: "ok" as const,
                depth: Number(depth),
              })),
              ...state.spans,
            ];
        set({
          articles: replaceArticle(state.articles, {
            ...article,
            state: "live",
            live: true,
            indexed: false,
          }),
          writes: { ...state.writes, [`${id}:${article.bodyHash}`]: traceId },
          spans,
          events: prior
            ? state.events
            : [
                {
                  id: nid("evt"),
                  type: "PublicationRecorded",
                  detail: `One remote post for ${article.bodyHash}. Indexed is still unknown.`,
                },
                ...state.events,
              ].slice(0, 12),
        });
        return {
          ok: true,
          note: prior
            ? "That revision was already published. No second post was created."
            : "Live on the destination. Search indexing is a separate, later signal.",
        };
      },
      retireFact: (factId) => {
        const state = get();
        const fact = state.facts.find((item) => item.id === factId);
        if (!fact) return { ok: false, reason: "Fact not found." };
        if (state.actingAs !== "owner") {
          return { ok: false, reason: "Only the owner can retire a product fact." };
        }
        const facts = state.facts.map((item) =>
          item.id === factId
            ? { ...item, state: "retired" as const, version: item.version + 1 }
            : item,
        );
        const articles = state.articles.map((article) => {
          const cites = article.claims.some((claim) => claim.factId === factId);
          if (!cites || article.state === "draft" || article.state === "blocked") return article;
          const sentence = article.claims.find((claim) => claim.factId === factId);
          return {
            ...article,
            state: "blocked" as const,
            approvedHash: null,
            live: false,
            indexed: null,
            blockedReason: `Evidence retired. Affected sentence: ${sentence?.text ?? fact.title}`,
          };
        });
        set({
          facts,
          articles,
          events: [
            {
              id: nid("evt"),
              type: "FactRetired",
              detail: `${fact.title} retired. Dependent approvals were dropped.`,
            },
            ...state.events,
          ].slice(0, 12),
        });
        return { ok: true, note: "Fact retired. Scheduled publishing of dependent text is blocked." };
      },
      runCheck: () =>
        set((state) => ({
          lastChecked: "just now",
          findings: state.findings.some((item) => item.id === "find-demo" && item.severity === "urgent")
            ? state.findings
            : state.findings.map((item) =>
                item.id === "find-demo"
                  ? { ...item, detail: "Checked again from a second location. The demo form still completes." }
                  : item,
              ),
          spans: [
            {
              id: nid("span"),
              traceId: nid("trace"),
              service: "monitoring",
              name: "release check",
              status: "ok",
              depth: 0,
            },
            ...state.spans,
          ],
        })),
      breakDemo: () =>
        set((state) => ({
          findings: state.findings.map((item) =>
            item.id === "find-demo"
              ? {
                  ...item,
                  severity: "urgent",
                  title: "Demo form cannot be reached",
                  detail:
                    "The pricing page is public, but the demo step returns an error. Confirmed twice. No page was changed automatically.",
                }
              : item,
          ),
        })),
      restoreDemo: () =>
        set((state) => ({
          lastChecked: "just now",
          findings: state.findings.map((item) =>
            item.id === "find-demo"
              ? {
                  ...item,
                  severity: "ok",
                  title: "Your demo form is working",
                  detail: "Recovery confirmed. The incident can close.",
                }
              : item,
          ),
        })),
      reset: () => set(seed()),
    }),
    { name: "release-seo-workspace", version: 1 },
  ),
);

export function verifiedCount(facts: Fact[]): number {
  return facts.filter((fact) => fact.state === "verified").length;
}
