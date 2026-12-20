import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { Files, FileCheck2, Search, X } from "lucide-react";
import { api } from "./api";

type Source = { id: string; filename: string };
export type Sources = Source[] | null;

export function useDocumentSources() {
  const location = useLocation();
  const initial = new URLSearchParams(location.search).get("document");
  const [sources, setSources] = useState<Sources>(() =>
    initial
      ? [{ id: initial, filename: location.state?.filename || "" }]
      : null,
  );
  useEffect(() => {
    if (!initial || location.state?.filename) return;
    let active = true;
    api<{ items: Source[] }>(
      "/document-options?document_id=" + encodeURIComponent(initial),
    )
      .then(({ items }) => {
        if (active)
          setSources(
            (current) =>
              current?.map((s) =>
                s.id === initial
                  ? {
                      id: initial,
                      filename: items[0]?.filename || "Unavailable document",
                    }
                  : s,
              ) ?? null,
          );
      })
      .catch(() => {
        if (active)
          setSources(
            (current) =>
              current?.map((s) =>
                s.id === initial
                  ? { ...s, filename: "Unavailable document" }
                  : s,
              ) ?? null,
          );
      });
    return () => {
      active = false;
    };
  }, [initial, location.state]);
  return [sources, setSources] as const;
}

export function sourcePayload(sources: Sources) {
  return sources === null ? {} : { document_ids: sources.map((s) => s.id) };
}

export function DocumentSources({
  label,
  value,
  onChange,
  disabled,
}: {
  label: string;
  value: Sources;
  onChange: (sources: Sources) => void;
  disabled: boolean;
}) {
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [options, setOptions] = useState<{ items: Source[]; total: number }>();
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const choosing = value !== null;
  useEffect(() => {
    if (!choosing) return;
    let active = true;
    setOptions(undefined);
    setError("");
    const timer = setTimeout(
      () => {
        api<{ items: Source[]; total: number }>(
          "/document-options?" +
            new URLSearchParams({ q: query, page: String(page) }),
        )
          .then((result) => {
            if (active) setOptions(result);
          })
          .catch((e) => {
            if (active) setError(e.message);
          });
      },
      query ? 150 : 0,
    );
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [choosing, query, page, retry]);
  return (
    <fieldset disabled={disabled} className="document-sources">
      <legend>{label}</legend>
      <div className="source-modes">
        <button
          type="button"
          aria-pressed={!choosing}
          onClick={() => onChange(null)}
        >
          <Files size={16} />
          Entire library
        </button>
        <button
          type="button"
          aria-pressed={choosing}
          onClick={() => {
            if (!choosing) onChange([]);
          }}
        >
          <FileCheck2 size={16} />
          Choose documents
        </button>
      </div>
      {value && (
        <div className="source-picker">
          {value.length > 0 && (
            <div className="selected-sources">
              {value.map((s) => (
                <button
                  type="button"
                  key={s.id}
                  title={"Remove " + (s.filename || "document")}
                  onClick={() => onChange(value.filter((v) => v.id !== s.id))}
                >
                  {s.filename || "Selected document"}
                  <X size={13} />
                </button>
              ))}
            </div>
          )}
          <label className="search-input">
            <Search size={15} />
            <input
              aria-label="Find uploaded documents"
              placeholder="Find an uploaded file by name…"
              maxLength={200}
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setPage(1);
              }}
            />
          </label>
          <div className="source-options">
            {error ? (
              <p role="alert">
                {error}{" "}
                <button type="button" onClick={() => setRetry(retry + 1)}>
                  Retry
                </button>
              </p>
            ) : !options ? (
              <small role="status">Loading documents…</small>
            ) : !options.items.length ? (
              <small>
                {query
                  ? "No filenames match your search."
                  : "No uploaded documents yet."}
              </small>
            ) : (
              options.items.map((s) => (
                <label key={s.id}>
                  <input
                    type="checkbox"
                    checked={value.some((v) => v.id === s.id)}
                    onChange={(e) =>
                      onChange(
                        e.target.checked
                          ? [...value, s]
                          : value.filter((v) => v.id !== s.id),
                      )
                    }
                  />
                  {s.filename}
                </label>
              ))
            )}
          </div>
          {options && options.total > 12 && (
            <div className="source-pages">
              <button
                type="button"
                disabled={page === 1}
                onClick={() => setPage(page - 1)}
              >
                Previous
              </button>
              <small>
                Page {page} of {Math.ceil(options.total / 12)}
              </small>
              <button
                type="button"
                disabled={page * 12 >= options.total}
                onClick={() => setPage(page + 1)}
              >
                Next
              </button>
            </div>
          )}
          {!value.length && (
            <small>Select at least one file to continue.</small>
          )}
        </div>
      )}
    </fieldset>
  );
}
