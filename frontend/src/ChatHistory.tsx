import { useEffect, useState } from "react";
import { MessageSquare } from "lucide-react";
import { api } from "./api";

type Thread = { id: string; question: string; updated_at: string };

export function ChatHistory({
  current,
  revision,
  onOpen,
}: {
  current: string | null;
  revision: number;
  onOpen: (id: string) => void;
}) {
  const [page, setPage] = useState(1);
  const [threads, setThreads] = useState<Thread[]>([]);
  const [more, setMore] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    setPage(1);
  }, [revision]);
  useEffect(() => {
    let active = true;
    let sequence = 0;
    async function load() {
      const request = ++sequence;
      setLoading(true);
      try {
        const result = await api<{ items: Thread[]; has_more?: boolean }>(
          "/conversations?page=" + page,
        );
        if (active && request === sequence) {
          setThreads(result.items);
          setMore(Boolean(result.has_more));
          setError("");
        }
      } catch (e) {
        if (active && request === sequence) setError((e as Error).message);
      } finally {
        if (active && request === sequence) setLoading(false);
      }
    }
    void load();
    window.addEventListener("focus", load);
    return () => {
      active = false;
      window.removeEventListener("focus", load);
    };
  }, [page, revision, retry]);
  return (
    <section className="chat-history" aria-label="Previous chats">
      <h2 className="workspace-label">Previous chats</h2>
      {error && (
        <p role="alert">
          {error} <button onClick={() => setRetry((n) => n + 1)}>Retry</button>
        </p>
      )}
      {!threads.length && !error && (
        <p role="status">
          {loading
            ? "Loading chats…"
            : "Your chats will appear here after your first answer."}
        </p>
      )}
      <ul>
        {threads.map((thread) => (
          <li key={thread.id}>
            <button
              title={thread.question}
              aria-current={current === thread.id ? "page" : undefined}
              onClick={() => onOpen(thread.id)}
            >
              <MessageSquare size={14} />
              <span>{thread.question}</span>
            </button>
          </li>
        ))}
      </ul>
      {(page > 1 || more) && (
        <div className="history-pages">
          <button
            disabled={loading || page === 1}
            onClick={() => setPage((n) => n - 1)}
          >
            Newer
          </button>
          <button
            disabled={loading || !more}
            onClick={() => setPage((n) => n + 1)}
          >
            Older
          </button>
        </div>
      )}
    </section>
  );
}
