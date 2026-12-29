import { createFileRoute, Link } from "@tanstack/react-router";
import { StatePill } from "@/components/state-pill";
import { useRelease } from "@/lib/release/store";

export const Route = createFileRoute("/articles/")({ component: Articles });

function Articles() {
  const articles = useRelease((state) => state.articles);

  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm font-medium text-muted">Editorial</p>
        <h1 className="mt-1 text-3xl font-semibold text-navy">Articles</h1>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-muted">
          Each draft cites owner-approved facts. A new sentence starts a new revision.
          Save draft and Publish stay separate on purpose.
        </p>
      </header>
      <ul className="space-y-3">
        {articles.map((article) => (
          <li key={article.id}>
            <Link
              to="/articles/$articleId"
              params={{ articleId: article.id }}
              className="block rounded-card border border-line bg-surface p-5 transition-colors hover:border-teal"
            >
              <div className="flex flex-wrap items-center gap-2">
                <StatePill state={article.state} />
                <span className="text-xs text-muted">Revision {article.revision}</span>
              </div>
              <h2 className="mt-3 text-lg font-semibold text-navy">{article.title}</h2>
              <p className="mt-1 text-sm text-muted">/{article.slug}</p>
              {article.blockedReason && (
                <p className="mt-3 text-sm text-danger">{article.blockedReason}</p>
              )}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
