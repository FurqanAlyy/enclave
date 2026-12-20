import { useEffect, useState } from "react";
import {
  Minus,
  Plus,
  ChevronLeft,
  ChevronRight,
  Search,
  ExternalLink,
} from "lucide-react";
type Page = { page: number; text: string; method: string };
export function ReviewViewer({
  id,
  pages,
  page,
  change,
  field,
}: {
  id: string;
  pages: Page[];
  page: number;
  change: (page: number) => void;
  field: string;
}) {
  const [zoom, setZoom] = useState(100);
  const [query, setQuery] = useState("");
  const [failed, setFailed] = useState(false);
  const total = Math.max(1, ...pages.map((p) => p.page));
  const original = "/api/documents/" + id + "/download?inline=true";
  const url =
    "/api/documents/" +
    id +
    "/pages/" +
    page +
    "/preview" +
    (field ? "?field_id=" + encodeURIComponent(field) : "");
  useEffect(() => setFailed(false), [url]);
  const matches = query.trim()
    ? pages.filter((p) =>
        p.text.toLowerCase().includes(query.trim().toLowerCase()),
      )
    : [];
  return (
    <>
      <nav className="page-rail" aria-label="Document pages">
        <h3>Pages</h3>
        {(pages.length ? pages : [{ page: 1 }]).map((p) => (
          <button
            key={p.page}
            aria-label={"View page " + p.page}
            aria-current={page === p.page ? "page" : undefined}
            onClick={() => change(p.page)}
          >
            <img
              loading="lazy"
              alt=""
              src={
                "/api/documents/" +
                id +
                "/pages/" +
                p.page +
                "/preview?thumbnail=true"
              }
            />
            <span>{p.page}</span>
          </button>
        ))}
      </nav>
      <section className="review-canvas">
        <div className="canvas-tools">
          <button
            aria-label="Previous document page"
            disabled={page <= 1}
            onClick={() => change(page - 1)}
          >
            <ChevronLeft size={16} />
          </button>
          <span>
            {page} / {total}
          </span>
          <button
            aria-label="Next document page"
            disabled={page >= total}
            onClick={() => change(page + 1)}
          >
            <ChevronRight size={16} />
          </button>
          <i />
          <button
            aria-label="Zoom out"
            disabled={zoom <= 50}
            onClick={() => setZoom(zoom - 25)}
          >
            <Minus size={15} />
          </button>
          <span>{zoom}%</span>
          <button
            aria-label="Zoom in"
            disabled={zoom >= 200}
            onClick={() => setZoom(zoom + 25)}
          >
            <Plus size={15} />
          </button>
          <a
            href={original + "#page=" + page}
            target="_blank"
            rel="noreferrer"
            aria-label="Open original in a new tab"
          >
            <ExternalLink size={15} />
          </a>
        </div>
        <div className="within-search">
          <Search size={14} />
          <input
            value={query}
            aria-label="Find within document"
            placeholder="Find within document"
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
        {query.trim() && (
          <div className="page-matches">
            {matches.length
              ? matches.map((p) => (
                  <button onClick={() => change(p.page)} key={p.page}>
                    Page {p.page}
                  </button>
                ))
              : "No matching pages"}
          </div>
        )}
        <div className="paper-stage">
          {failed ? (
            <p>
              Page preview unavailable.{" "}
              <a href={original} target="_blank" rel="noreferrer">
                Open original
              </a>
            </p>
          ) : (
            <img
              key={url}
              src={url}
              alt={"Original document, page " + page}
              onError={() => setFailed(true)}
              style={{ width: zoom + "%" }}
            />
          )}
        </div>
      </section>
    </>
  );
}
