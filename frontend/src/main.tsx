import React, { useEffect, useState, useCallback } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Link,
  useParams,
  useLocation,
  useNavigate,
} from "react-router-dom";
import {
  LayoutDashboard,
  UploadCloud,
  Files,
  Search,
  MessageSquare,
  ShieldCheck,
  ArrowUpRight,
  ArrowRight,
  Plus,
  FileText,
  CheckCircle2,
  Clock3,
  Copy,
  Download,
  Trash2,
  RefreshCw,
  Send,
  Sparkles,
  ChevronLeft,
  ChevronRight,
  AlertCircle,
  X,
  Menu,
  LoaderCircle,
  Database,
  Settings2,
  HardDrive,
  MoreHorizontal,
  History,
  BookOpen,
  SlidersHorizontal,
} from "lucide-react";
import {
  api,
  post,
  upload,
  categories,
  Doc,
  Field,
  Result,
  Message,
} from "./api";
import { AccountEvents, AccountForm, RequireAccount, SignOut } from "./Account";
import "./styles.css";
import Home from "./Home";
import {
  DocumentSources,
  useDocumentSources,
  sourcePayload,
} from "./DocumentSources";
import { ChatHistory } from "./ChatHistory";
import { ReviewViewer } from "./ReviewViewer";
import { Wordmark } from "./Design";

function useLoad<T>(load: () => Promise<T>, deps: unknown[] = [], poll = 0) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const reload = useCallback(async () => {
    try {
      setData(await load());
      setError("");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }, deps);
  useEffect(() => {
    let active = true;
    setLoading(true);
    setData(undefined);
    setError("");
    const run = async () => {
      try {
        const value = await load();
        if (active) {
          setData(value);
          setError("");
        }
      } catch (e) {
        if (active) setError((e as Error).message);
      } finally {
        if (active) setLoading(false);
      }
    };
    void run();
    const timer = poll ? setInterval(run, poll) : undefined;
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, deps);
  return { data, error, loading, reload };
}
const date = (v: string) =>
  new Date(v).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
const size = (v: number) =>
  v === 0
    ? "0 B"
    : v < 1024
      ? v + " B"
      : v < 1048576
        ? `${Math.round(v / 1024)} KB`
        : `${(v / 1048576).toFixed(1)} MB`;
function ErrorBox({ message }: { message: string }) {
  return message ? (
    <div className="notice error" role="alert">
      <AlertCircle size={18} />
      <span>{message}</span>
    </div>
  ) : null;
}
function Loading() {
  return (
    <div className="empty">
      <LoaderCircle className="spin" /> Loading your workspace…
    </div>
  );
}
function Empty({
  text = "Your documents will appear here.",
}: {
  text?: string;
}) {
  return (
    <div className="empty">
      <Files size={32} />
      <h3>Nothing here yet</h3>
      <p>{text}</p>
      <Link className="btn secondary" to="/upload">
        Upload documents <ArrowRight size={15} />
      </Link>
    </div>
  );
}
function Badge({ status }: { status: string }) {
  return (
    <span className={`badge ${status.toLowerCase()}`}>
      <i />
      {status}
    </span>
  );
}
function Title({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children?: React.ReactNode;
}) {
  return (
    <div className="page-heading">
      <div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {children}
    </div>
  );
}
function Workspace({ email, guest }: { email: string; guest: boolean }) {
  const [menu, setMenu] = useState(false);
  const location = useLocation();
  useEffect(() => setMenu(false), [location]);
  const health = useLoad(
    () => api<{ database: boolean; gemini_configured: boolean }>("/health"),
    [],
    15000,
  );
  const navigate = useNavigate();
  const [conversation, setConversation] = useState(
    () =>
      (!guest && sessionStorage.getItem("docuvault-conversation:" + email)) ||
      crypto.randomUUID(),
  );
  const [historyRevision, setHistoryRevision] = useState(0);
  useEffect(() => {
    if (!guest)
      sessionStorage.setItem("docuvault-conversation:" + email, conversation);
  }, [email, guest, conversation]);
  const searchBox = React.useRef<HTMLInputElement>(null);
  const settings = React.useRef<HTMLDialogElement>(null);
  const [globalQuery, setGlobalQuery] = useState("");
  const [compact, setCompact] = useState(
    () =>
      !guest && localStorage.getItem("enclave-density:" + email) === "compact",
  );
  const usage = useLoad(
    () => api<Stats>("/stats"),
    [location.pathname],
    location.pathname === "/workspace" ? 5000 : 30000,
  );
  const navigation = [
    ["/workspace", "Overview", LayoutDashboard],
    ["/library", "Documents", Files],
    ["/upload", "Upload documents", UploadCloud],
    ["/search", "Advanced search", Search],
    ["/assistant", "Document assistant", MessageSquare],
  ] as const;
  useEffect(() => {
    function shortcut(event: KeyboardEvent) {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        searchBox.current?.focus();
      }
      if (event.key === "Escape") {
        setMenu(false);
        document
          .querySelectorAll<HTMLDetailsElement>("details.profile[open]")
          .forEach((d) => (d.open = false));
      }
    }
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, []);
  const initials = email.slice(0, 1).toUpperCase();
  return (
    <div className={"shell" + (compact ? " compact" : "")}>
      <aside id="workspace-sidebar" className={menu ? "sidebar open" : "sidebar"}>
        <Wordmark />
        <nav aria-label="Workspace navigation">
          {navigation.map(([path, label, Icon], i) => (
            <React.Fragment key={path}>
              {(i === 0 || i === 4) && (
                <div className="workspace-label">
                  {i === 0 ? "Workspace" : "Intelligence"}
                </div>
              )}
              <NavLink end to={path}>
                <Icon size={17} />
                {label}
              </NavLink>
            </React.Fragment>
          ))}
        </nav>
        {!guest && (
          <ChatHistory
            current={location.pathname === "/assistant" ? conversation : null}
            revision={historyRevision}
            onOpen={(id) => {
              setConversation(id);
              setMenu(false);
              if (location.pathname !== "/assistant") navigate("/assistant");
            }}
          />
        )}
        <div className="rail-bottom">
          <button
            onClick={() => {
              setMenu(false);
              settings.current?.showModal();
            }}
          >
            <Settings2 size={16} /> Settings
          </button>
          <div>
            <HardDrive size={16} />
            <span>
              Storage used{" "}
              <strong>
                {usage.data ? size(usage.data.storage_bytes) : "—"}
              </strong>
            </span>
          </div>
          <div className="rail-user">
            <span className="avatar">{initials}</span>
            <span>{email}</span>
          </div>
        </div>
      </aside>
      <dialog
        ref={settings}
        className="settings-dialog"
        aria-labelledby="settings-title"
      >
        <form method="dialog">
          <h2 id="settings-title">Workspace settings</h2>
          <button className="icon-button" aria-label="Close settings">
            <X size={18} />
          </button>
        </form>
        <label>
          Table density
          <select
            value={compact ? "compact" : "comfortable"}
            onChange={(e) => {
              setCompact(e.target.value === "compact");
              if (!guest)
                localStorage.setItem(
                  "enclave-density:" + email,
                  e.target.value,
                );
            }}
          >
            <option value="comfortable">Comfortable</option>
            <option value="compact">Compact</option>
          </select>
        </label>
        <p>
          {health.loading
            ? "Checking connection…"
            : health.data?.database
              ? "Database connected"
              : "Database offline"}
        </p>
        <SignOut email={email} guest={guest} />
      </dialog>
      {menu && (
        <button
          className="nav-scrim"
          onClick={() => setMenu(false)}
          aria-label="Close navigation"
        />
      )}
      <div className="main-shell">
        <header className="workspace-header">
          <button
            className="icon-button mobile-menu"
            onClick={() => setMenu(!menu)}
            aria-expanded={menu}
            aria-label="Toggle navigation"
            aria-controls="workspace-sidebar"
          >
            {menu ? <X /> : <Menu />}
          </button>
          <span className="breadcrumb">
            Workspace <span>/</span>{" "}
            <b>
              {navigation.find(([path]) => path === location.pathname)?.[1] ||
                "Document review"}
            </b>
          </span>
          <form
            className="global-search"
            onSubmit={(e) => {
              e.preventDefault();
              navigate("/library?q=" + encodeURIComponent(globalQuery.trim()));
            }}
          >
            <Search size={15} />
            <input
              ref={searchBox}
              value={globalQuery}
              onChange={(e) => setGlobalQuery(e.target.value)}
              placeholder="Search library"
              aria-label="Search entire library"
            />
            <kbd>{navigator.platform.includes("Mac") ? "⌘" : "Ctrl"} K</kbd>
          </form>
          <details className="profile">
            <summary aria-label="Account menu" className="avatar">
              {initials}
            </summary>
            <div className="popover">
              <SignOut email={email} guest={guest} />
              <Link to="/">Product home</Link>
            </div>
          </details>
        </header>
        <main>
          {guest && (
            <aside className="guest-notice">
              <div>
                <strong>Temporary guest workspace</strong>
                <p>
                  Chat clears when you leave the assistant. Guest files are
                  removed when you end the session, switch to an account, or
                  reach the one-hour limit.
                </p>
              </div>
              <Link to="/signin">Sign in</Link>
              <Link to="/signup">Create account</Link>
            </aside>
          )}
          <Routes>
            <Route path="/workspace" element={<Dashboard {...usage} />} />
            <Route path="/upload" element={<Upload />} />
            <Route
              path="/library"
              element={<Library key={location.search} />}
            />
            <Route path="/documents/:id" element={<Details />} />
            <Route
              path="/search"
              element={<AdvancedSearch key={location.search} />}
            />
            <Route
              path="/assistant"
              element={
                <Assistant
                  key={location.search}
                  conversation={conversation}
                  guest={guest}
                  onNew={() => setConversation(crypto.randomUUID())}
                  onSaved={() => setHistoryRevision((n) => n + 1)}
                />
              }
            />
            <Route
              path="*"
              element={
                <section className="empty">
                  <h1>Page not found</h1>
                  <Link className="btn secondary" to="/workspace">
                    Back to workspace
                  </Link>
                </section>
              }
            />
          </Routes>
        </main>
      </div>
    </div>
  );
}
interface Stats {
  storage_bytes: number;
  activity: {
    id: string;
    filename: string;
    status: string;
    updated_at: string;
  }[];
  total: number;
  statuses: Record<string, number>;
  duplicates: number;
  categories: { category: string; count: number }[];
  recent: Doc[];
}
function Dashboard({
  data,
  error,
  loading,
}: {
  data?: Stats;
  error: string;
  loading: boolean;
}) {
  return (
    <>
      <Title
        title="Workspace overview"
        description="Review processing activity and pick up a recent document."
      >
        <Link to="/upload" className="btn">
          <Plus size={17} />
          Upload documents
        </Link>
      </Title>
      <ErrorBox message={error} />
      {loading ? (
        <Loading />
      ) : (
        <>
          <section className="stats-grid">
            {[
              {
                title: "Total documents",
                value: data?.total,
                icon: Files,
                sub: "Your complete library",
                color: "blue",
              },
              {
                title: "Processed",
                value: data?.statuses.Completed || 0,
                icon: CheckCircle2,
                sub: "Extracted and organized",
                color: "green",
              },
              {
                title: "In progress",
                value:
                  (data?.statuses.Pending || 0) +
                  (data?.statuses.Processing || 0),
                icon: Clock3,
                sub: `${data?.statuses.Failed || 0} documents failed`,
                color: "amber",
              },
              {
                title: "Requires review",
                value: data?.statuses.Failed || 0,
                icon: AlertCircle,
                sub: "Failed processing jobs",
                color: "purple",
              },
            ].map((s) => (
              <div className="stat-card" key={s.title}>
                <div className="stat-top">
                  <span>{s.title}</span>
                  <span className={"stat-icon " + s.color}>
                    <s.icon size={18} />
                  </span>
                </div>
                <strong>{error ? "—" : (s.value ?? 0)}</strong>
                <small>{s.sub}</small>
              </div>
            ))}
          </section>
          {data && (
            <div className="dashboard-columns">
              <section className="panel recent">
                <div className="panel-heading">
                  <div>
                    <h2>Recent documents</h2>
                    <p>The latest additions to your library</p>
                  </div>
                  <Link to="/library">
                    View all <ArrowRight size={15} />
                  </Link>
                </div>
                {data?.recent.length ? (
                  <DocumentTable documents={data.recent} compact />
                ) : (
                  <Empty />
                )}
              </section>
              <section className="panel activity">
                <div className="panel-heading">
                  <h2>Recent activity</h2>
                  <History size={17} />
                </div>
                {data.activity.map((row) => (
                  <Link key={row.id} to={"/documents/" + row.id}>
                    <strong>{row.filename}</strong>
                    <small>
                      {row.status} · {date(row.updated_at)}
                    </small>
                  </Link>
                ))}
                {!data.activity.length && (
                  <p>
                    Processing updates will appear here after your first upload.
                  </p>
                )}
                <details>
                  <summary>Library breakdown</summary>
                  {data.categories.map((c) => (
                    <p key={c.category}>
                      {c.category} · {c.count}
                    </p>
                  ))}
                  <p>Duplicates prevented · {data.duplicates}</p>
                </details>
              </section>
            </div>
          )}
        </>
      )}
    </>
  );
}
function DocumentTable({
  documents,
  compact = false,
  onChange,
}: {
  documents: Doc[];
  compact?: boolean;
  onChange?: () => void;
}) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  async function action(doc: Doc, type: string) {
    if (
      type === "delete" &&
      !confirm(`Delete ${doc.filename} and all its extracted data?`)
    )
      return;
    if (
      type === "reprocess" &&
      !confirm(
        "Reprocessing replaces extracted fields, including manual corrections. Continue?",
      )
    )
      return;
    setBusy(doc.id);
    try {
      await api(
        `/documents/${doc.id}${type === "delete" ? "" : "/reprocess"}`,
        { method: type === "delete" ? "DELETE" : "POST" },
      );
      onChange?.();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy("");
    }
  }
  return (
    <>
      <ErrorBox message={error} />
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Document name</th>
              <th>Category</th>
              <th>Status</th>
              {!compact && <th>Uploaded</th>}
              <th>
                <span className="sr-only">Actions</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {documents.map((doc) => (
              <tr key={doc.id}>
                <td>
                  <Link className="file-cell" to={`/documents/${doc.id}`}>
                    <span className="file-icon">
                      <FileText size={20} />
                    </span>
                    <span>
                      <strong>{doc.filename}</strong>
                      <small>
                        {size(doc.size)}
                        {doc.page_count ? ` · ${doc.page_count} pages` : ""}
                      </small>
                    </span>
                  </Link>
                </td>
                <td>
                  <span className="category">{doc.category}</span>
                </td>
                <td>
                  <Badge status={doc.status} />
                </td>
                {!compact && (
                  <td className="muted nowrap">{date(doc.created_at)}</td>
                )}
                <td>
                  <div className="row-actions">
                    {compact ? (
                      <Link
                        to={`/documents/${doc.id}`}
                        className="icon-button"
                        aria-label={`View ${doc.filename}`}
                      >
                        <ArrowUpRight size={17} />
                      </Link>
                    ) : (
                      <details className="row-menu">
                        <summary
                          className="icon-button"
                          aria-label={"Actions for " + doc.filename}
                        >
                          <MoreHorizontal size={17} />
                        </summary>
                        <div>
                          <a
                            className="icon-button"
                            href={`/api/documents/${doc.id}/download`}
                            title="Download"
                          >
                            <Download size={16} />
                            Download
                          </a>
                          <button
                            className="icon-button"
                            disabled={
                              busy === doc.id ||
                              ["Pending", "Processing"].includes(doc.status)
                            }
                            onClick={() => action(doc, "reprocess")}
                            title="Reprocess (replaces field corrections)"
                          >
                            <RefreshCw size={16} />
                            Reprocess
                          </button>
                          <button
                            className="icon-button danger"
                            disabled={
                              busy === doc.id ||
                              ["Pending", "Processing"].includes(doc.status)
                            }
                            onClick={() => action(doc, "delete")}
                            title="Delete"
                          >
                            <Trash2 size={16} />
                            Delete
                          </button>
                        </div>
                      </details>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
function Pagination({
  page,
  total,
  onPage,
}: {
  page: number;
  total: number;
  onPage: (n: number) => void;
}) {
  return (
    <div className="pagination">
      <span>
        {total} results · Page {page} of {Math.max(1, Math.ceil(total / 12))}
      </span>
      <div>
        <button
          className="icon-button"
          disabled={page === 1}
          onClick={() => onPage(page - 1)}
          aria-label="Previous page"
        >
          <ChevronLeft size={17} />
        </button>
        <button
          className="icon-button"
          disabled={page * 12 >= total}
          onClick={() => onPage(page + 1)}
          aria-label="Next page"
        >
          <ChevronRight size={17} />
        </button>
      </div>
    </div>
  );
}
function Library() {
  const [sort, setSort] = useState("default");
  const initialQuery = new URLSearchParams(useLocation().search).get("q") || "";
  const [q, setQ] = useState(initialQuery);
  const [query, setQuery] = useState(initialQuery);
  const [category, setCategory] = useState("");
  const [page, setPage] = useState(1);
  const { data, error, loading, reload } = useLoad(
    () =>
      api<Result>(
        `/documents?${new URLSearchParams({ q: query, sort, ...(category ? { category } : {}), page: String(page) })}`,
      ),
    [query, category, page, sort],
    5000,
  );
  return (
    <>
      <Title
        title="Document library"
        description="Browse originals, review processing status, and open extracted fields."
      >
        <Link to="/upload" className="btn">
          <Plus size={17} />
          Upload documents
        </Link>
      </Title>
      <section className="panel">
        <form
          className="toolbar"
          onSubmit={(e) => {
            e.preventDefault();
            setQuery(q);
            setPage(1);
          }}
        >
          <div className="search-input">
            <Search size={18} />
            <input
              aria-label="Search library"
              placeholder="Search your documents…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </div>
          <select
            aria-label="Filter category"
            value={category}
            onChange={(e) => {
              setCategory(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All categories</option>
            {categories.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
          <select
            aria-label="Sort documents"
            value={sort}
            onChange={(e) => {
              setSort(e.target.value);
              setPage(1);
            }}
          >
            <option value="default">Default order</option>
            <option value="newest">Newest first</option>
            <option value="oldest">Oldest first</option>
            <option value="name">Name A–Z</option>
            <option value="size">Largest first</option>
          </select>
          <button className="btn secondary">Search</button>
        </form>
        <ErrorBox message={error} />
        {loading ? (
          <Loading />
        ) : data?.items.length ? (
          <>
            <DocumentTable documents={data.items} onChange={reload} />
            <Pagination page={page} total={data.total} onPage={setPage} />
          </>
        ) : (
          !error && (
            <Empty text="Upload a document or try a different search." />
          )
        )}
      </section>
    </>
  );
}
function Upload() {
  const [files, setFiles] = useState<File[]>([]);
  const [drag, setDrag] = useState(false);
  const [progress, setProgress] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [results, setResults] = useState<
    Awaited<ReturnType<typeof upload>>["items"]
  >([]);
  const tracked = results.flatMap((result) =>
    result.document ? [result.document.id] : [],
  );
  const statuses = useLoad(
    () =>
      tracked.length
        ? post<Result>("/search", { document_ids: tracked, page_size: 30 })
        : Promise.resolve({ items: [], total: 0 }),
    [results],
    tracked.length ? 3000 : 0,
  );
  function add(items: File[]) {
    const valid = items.filter((f) => /\.(pdf|png|jpe?g)$/i.test(f.name));
    if (valid.length !== items.length)
      setError("Only PDF, PNG and JPEG files are supported.");
    else setError("");
    if (files.length + valid.length > 30) {
      setError(
        "A batch can contain up to 30 files. Remove files or start a second batch.",
      );
      return;
    }
    setFiles((old) => [...old, ...valid]);
  }
  async function submit() {
    setBusy(true);
    setError("");
    setProgress(0);
    try {
      const r = await upload(files, setProgress);
      setResults(r.items);
      setFiles([]);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <Title
        title="Upload documents"
        description="Add PDFs or images to extract their text and fields."
      />
      <ErrorBox message={error} />
      <section className="panel upload-panel">
        <label
          className={`dropzone ${drag ? "dragging" : ""} ${busy ? "disabled" : ""}`}
          onDragOver={(e) => {
            e.preventDefault();
            if (!busy) setDrag(true);
          }}
          onDragLeave={() => setDrag(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDrag(false);
            if (!busy) add(Array.from(e.dataTransfer.files));
          }}
        >
          <input
            type="file"
            multiple
            accept=".pdf,.png,.jpg,.jpeg"
            disabled={busy}
            onChange={(e) => {
              add(Array.from(e.target.files || []));
              e.target.value = "";
            }}
          />
          <span className="upload-icon">
            <UploadCloud size={36} />
          </span>
          <h2>Drag & drop your documents here</h2>
          <p>
            or <strong>browse files</strong> from your computer
          </p>
          <span className="file-types">
            PDF <i /> PNG <i /> JPG <i /> JPEG
          </span>
          <small>Up to 30 files per batch · 50 MB per file by default</small>
        </label>
        {files.length > 0 && (
          <div className="queued-files">
            {files.map((f, i) => (
              <div key={i}>
                <FileText size={20} />
                <span>
                  {f.name}
                  <small>{size(f.size)}</small>
                </span>
                <button
                  className="icon-button"
                  disabled={busy}
                  onClick={() => setFiles(files.filter((_, j) => i !== j))}
                  aria-label={`Remove ${f.name}`}
                >
                  <X size={16} />
                </button>
              </div>
            ))}
          </div>
        )}
        <div className="upload-bottom">
          <span>
            <ShieldCheck size={16} /> Originals stored in your MongoDB library
          </span>
          <button
            className="btn"
            disabled={busy || !files.length}
            onClick={submit}
          >
            {busy ? (
              <LoaderCircle size={17} className="spin" />
            ) : (
              <UploadCloud size={17} />
            )}{" "}
            {busy
              ? `Uploading ${progress}%`
              : `Upload ${files.length || ""} document${files.length === 1 ? "" : "s"}`}
          </button>
        </div>
        {busy && (
          <div className="upload-wait" role="status">
            <LoaderCircle size={17} className="spin" />
            <span>
              <strong>Uploading your files…</strong>
              <small>Keep this page open while the upload finishes.</small>
            </span>
            <div className="progress">
              <div style={{ width: `${progress}%` }} />
            </div>
          </div>
        )}
      </section>
      {results.length > 0 && (
        <section className="panel">
          <div className="panel-heading">
            <h2>Upload results</h2>
          </div>
          {results.some((r) => !r.error && !r.duplicate &&
            ["Pending", "Processing"].includes(
              statuses.data?.items.find((d) => d.id === r.document?.id)?.status || r.document?.status || "",
            )) && (
            <div className="notice processing-note" role="status">
              <LoaderCircle size={18} className="spin" />
              <span>
                <strong>Document processing is underway.</strong> Text extraction, OCR, and indexing can take a few minutes, especially on the first upload. You can open a document to see its progress; it’s safe to leave this page.
              </span>
            </div>
          )}
          <ErrorBox message={statuses.error} />
          {results.map((r, i) => (
            <div className="upload-result" key={i}>
              {r.error ? (
                <>
                  <AlertCircle size={18} />
                  <span>
                    {r.filename}: {r.error}
                  </span>
                </>
              ) : (
                <>
                  <FileText size={20} />
                  <Link to={`/documents/${r.document!.id}`}>
                    {r.document!.filename}
                  </Link>
                  {r.duplicate ? (
                    <span className="badge duplicate">
                      <Copy size={12} /> Duplicate · existing document
                    </span>
                  ) : (
                    <Badge
                      status={
                        statuses.data?.items.find(
                          (d) => d.id === r.document!.id,
                        )?.status || r.document!.status
                      }
                    />
                  )}
                </>
              )}
            </div>
          ))}
        </section>
      )}
    </>
  );
}
function FieldEditor({
  field,
  documentId,
  onSave,
  onSelect,
  editable,
}: {
  field: Field;
  documentId: string;
  onSave: () => void;
  onSelect: () => void;
  editable: boolean;
}) {
  const [value, setValue] = useState(field.value);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => setValue(field.value), [field.value]);
  async function save() {
    setBusy(true);
    try {
      await api(`/documents/${documentId}/fields/${field.id}`, {
        method: "PATCH",
        body: JSON.stringify({ value }),
      });
      setError("");
      onSave();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="field-editor" onFocus={onSelect}>
      <div>
        <label htmlFor={field.id}>{field.kind.replaceAll("_", " ")}</label>
        <small>
          Page {field.page} · {Math.round(field.confidence * 100)}%
          {field.corrected ? " · corrected" : ""}
        </small>
      </div>
      <div className="field-input">
        <input
          id={field.id}
          readOnly={!editable}
          value={value}
          onChange={(e) => setValue(e.target.value)}
        />
        <button
          className="btn secondary"
          disabled={!editable || busy || value === field.value || !value.trim()}
          onClick={save}
        >
          Save
        </button>
      </div>
      <details>
        <summary onClick={onSelect}>Source · page {field.page}</summary>
        <p>{field.supporting_text}</p>
      </details>
      <ErrorBox message={error} />
    </div>
  );
}
function Details() {
  const { id } = useParams();
  const location = useLocation();
  const [tab, setTab] = useState("fields");
  const { data, error, loading, reload } = useLoad(
    () =>
      api<{
        document: Doc;
        fields: Field[];
        pages: { page: number; text: string; method: string }[];
        job: { progress: number; error?: string };
      }>("/documents/" + id),
    [id],
    5000,
  );
  const navigate = useNavigate();
  const [activeField, setActiveField] = useState("");
  const [mobileView, setMobileView] = useState("original");
  const totalPages = Math.max(1, data?.document.page_count || 0);
  const page = Math.max(
    1,
    Math.min(
      parseInt(new URLSearchParams(location.search).get("page") || "1", 10) ||
        1,
      totalPages,
    ),
  );
  function changePage(next: number) {
    setActiveField("");
    navigate("?page=" + next, { replace: true });
  }
  return (
    <>
      <Link className="back-link" to="/library">
        <ChevronLeft size={15} />
        Document library
      </Link>
      <ErrorBox message={error} />
      {loading ? (
        <Loading />
      ) : (
        data && (
          <>
            <Title
              title={data.document.filename}
              description={`${size(data.document.size)} · Uploaded ${date(data.document.created_at)} · ${data.document.page_count || 0} pages`}
            >
              <a
                className="btn secondary"
                href={`/api/documents/${id}/download`}
              >
                <Download size={16} />
                Download original
              </a>
            </Title>
            <div className="detail-meta">
              <Badge status={data.document.status} />
              <span className="category">{data.document.category}</span>
              <span>
                Classification confidence:{" "}
                {Math.round((data.document.confidence || 0) * 100)}%
              </span>
              <span>
                Semantic index:{" "}
                {data.document.semantic_indexed ? "ready" : "not ready"}
              </span>
              <Link
                to={`/search?document=${id}`}
                state={{ filename: data.document.filename }}
              >
                <Search size={15} />
                Search this document
              </Link>
              <Link
                to={`/assistant?document=${id}`}
                state={{ filename: data.document.filename }}
              >
                <MessageSquare size={15} />
                Chat with this document
              </Link>
            </div>
            {data.document.warnings?.map((w) => (
              <div key={w} className="notice">
                <AlertCircle size={18} />
                {w}
              </div>
            ))}
            <ErrorBox message={data.job?.error || ""} />
            {["Pending", "Processing"].includes(data.document.status) && (
              <div className="notice">
                <LoaderCircle size={18} className="spin" />
                Processing: {data.job?.progress || 0}%
              </div>
            )}
            <div className="review-switch">
              {["original", "fields"].map((view) => (
                <button
                  aria-pressed={mobileView === view}
                  key={view}
                  onClick={() => setMobileView(view)}
                >
                  {view === "original"
                    ? "Original document"
                    : "Fields and text"}
                </button>
              ))}
            </div>
            <div className={"detail-grid show-" + mobileView}>
              <ReviewViewer
                id={id!}
                page={page}
                pages={data.pages}
                field={activeField}
                change={changePage}
              />
              <section className="panel extracted">
                <div className="tabs">
                  <button
                    className={tab === "fields" ? "active" : ""}
                    onClick={() => setTab("fields")}
                  >
                    Extracted fields <span>{data.fields.length}</span>
                  </button>
                  <button
                    className={tab === "text" ? "active" : ""}
                    onClick={() => setTab("text")}
                  >
                    Full text
                  </button>
                </div>
                <div className="export-row">
                  <span>Review and refine your data</span>
                  <a href={`/api/documents/${id}/export?format=csv`}>
                    CSV <Download size={13} />
                  </a>
                  <a href={`/api/documents/${id}/export?format=json`}>
                    JSON <Download size={13} />
                  </a>
                </div>
                <div className="extracted-body">
                  {tab === "fields" ? (
                    data.fields.length ? (
                      data.fields.map((f) => (
                        <FieldEditor
                          key={f.id}
                          field={f}
                          documentId={id!}
                          editable={data.document.status === "Completed"}
                          onSave={reload}
                          onSelect={() => {
                            setActiveField(f.id);
                            if (page !== f.page)
                              navigate("?page=" + f.page, { replace: true });
                          }}
                        />
                      ))
                    ) : (
                      <p className="muted">No fields extracted yet.</p>
                    )
                  ) : (
                    data.pages.map((p) => (
                      <article
                        className="text-page"
                        key={p.page}
                        id={`page-${p.page}`}
                      >
                        <h3>
                          Page {p.page}
                          <span>{p.method}</span>
                        </h3>
                        <pre>{p.text || "No readable text on this page."}</pre>
                      </article>
                    ))
                  )}
                </div>
              </section>
            </div>
          </>
        )
      )}
    </>
  );
}
interface FilterValues {
  category: string;
  name: string;
  reference: string;
  date_from: string;
  date_to: string;
  amount_min: string;
  amount_max: string;
}
const blankFilters: FilterValues = {
  category: "",
  name: "",
  reference: "",
  date_from: "",
  date_to: "",
  amount_min: "",
  amount_max: "",
};
function filtersPayload(filters: FilterValues) {
  return Object.fromEntries(
    Object.entries(filters)
      .filter(([, v]) => v !== "")
      .map(([k, v]) => [k, k.startsWith("amount") ? Number(v) : v]),
  );
}
function Filters({
  value,
  onChange,
}: {
  value: FilterValues;
  onChange: (v: FilterValues) => void;
}) {
  return (
    <div className="filters-grid">
      <label>
        Category
        <select
          value={value.category}
          onChange={(e) => onChange({ ...value, category: e.target.value })}
        >
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
      </label>
      {[
        ["name", "Person or organization", "text"],
        ["reference", "Reference number", "text"],
        ["date_from", "Document date from", "date"],
        ["date_to", "Document date to", "date"],
        ["amount_min", "Minimum amount", "number"],
        ["amount_max", "Maximum amount", "number"],
      ].map(([key, label, type]) => (
        <label key={key}>
          {label}
          <input
            type={type}
            step={type === "number" ? "0.01" : undefined}
            value={value[key as keyof FilterValues]}
            onChange={(e) => onChange({ ...value, [key]: e.target.value })}
          />
        </label>
      ))}
    </div>
  );
}
function AdvancedSearch() {
  const [sources, setSources] = useDocumentSources();
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState("keyword");
  const [filters, setFilters] = useState(blankFilters);
  const [data, setData] = useState<Result>();
  const [page, setPage] = useState(1);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function run(p = 1) {
    if (sources?.length === 0 || busy) return;
    setBusy(true);
    setError("");
    try {
      setData(
        await post<Result>("/search", {
          query,
          mode,
          page: p,
          ...sourcePayload(sources),
          ...filtersPayload(filters),
        }),
      );
      setPage(p);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <Title
        title="Advanced search"
        description="Search by words, meaning, or the details that matter."
      />
      <section className="panel search-panel">
        <DocumentSources
          label="Search in"
          value={sources}
          disabled={busy}
          onChange={(value) => {
            setSources(value);
            setData(undefined);
            setPage(1);
            setError("");
          }}
        />
        <div className="mode-toggle">
          <button
            className={mode === "keyword" ? "active" : ""}
            onClick={() => setMode("keyword")}
          >
            <Search size={16} />
            Keyword
          </button>
          <button
            className={mode === "semantic" ? "active" : ""}
            onClick={() => setMode("semantic")}
          >
            <Sparkles size={16} />
            Semantic
          </button>
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void run();
          }}
        >
          <div className="search-bar">
            <div className="search-input">
              <Search size={19} />
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={
                  mode === "semantic"
                    ? "Describe what you’re looking for…"
                    : "Search text within your documents…"
                }
                aria-label="Search query"
              />
            </div>
            <button className="btn" disabled={busy || sources?.length === 0}>
              {busy ? (
                <LoaderCircle className="spin" size={17} />
              ) : (
                <Search size={17} />
              )}
              Search documents
            </button>
          </div>
          <Filters value={filters} onChange={setFilters} />
          <p className="filter-hint">
            Dates match extracted document dates. Amounts match individual
            extracted values; currencies are not converted.
          </p>
        </form>
      </section>
      <ErrorBox message={error} />
      {data && (
        <>
          <div className="results-heading">
            <h2>{data.total} matching documents</h2>
            {data.bounded && <span>Top 100 chunks · ranked by similarity</span>}
          </div>
          <div className="search-results">
            {data.items.map((doc) => (
              <Link
                className="panel search-result"
                key={doc.id}
                to={`/documents/${doc.id}${doc.page ? `?page=${doc.page}` : ""}`}
              >
                <div className="result-title">
                  <span className="file-icon">
                    <FileText size={23} />
                  </span>
                  <div>
                    <h3>{doc.filename}</h3>
                    <small>
                      {doc.category} ·{" "}
                      {doc.page ? `Page ${doc.page}` : date(doc.created_at)}
                    </small>
                  </div>
                  <ArrowUpRight size={18} />
                </div>
                <p>{doc.snippet || "No extracted text available."}</p>
                <div>
                  <Badge status={doc.status} />
                  {doc.score !== undefined && (
                    <span className="muted">
                      Relevance {doc.score.toFixed(2)}
                    </span>
                  )}
                </div>
              </Link>
            ))}
          </div>
          {data.total === 0 && (
            <Empty text="Try a broader query or remove some filters." />
          )}
          <Pagination page={page} total={data.total} onPage={run} />
        </>
      )}
    </>
  );
}
function Assistant({
  conversation,
  guest,
  onNew,
  onSaved,
}: {
  conversation: string;
  guest: boolean;
  onNew: () => void;
  onSaved: () => void;
}) {
  const activeConversation = React.useRef(conversation);
  activeConversation.current = conversation;
  const [loaded, setLoaded] = useState<string | null>(null);
  const [sources, setSources] = useDocumentSources();
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [operation, setOperation] = useState("answer");
  const [filters, setFilters] = useState(blankFilters);
  const [showFilters, setShowFilters] = useState(false);
  useEffect(() => {
    setMessages([]);
    setQuestion("");
    setError("");
    setBusy(false);
    setLoaded(null);
    if (guest) return;
    let active = true;
    api<{ items: Message[] }>(`/chat/${conversation}`)
      .then((r) => {
        if (active) {
          setMessages(r.items);
          setLoaded(conversation);
        }
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [conversation, guest]);
  async function ask(text = question) {
    if (!text.trim() || busy || (!guest && loaded !== conversation)) return;
    if (sources?.length === 0) {
      setError("Select at least one document.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const response = await post<Omit<Message, "question">>("/chat", {
        question: text,
        conversation_id: conversation,
        operation,
        ...filtersPayload(filters),
        ...sourcePayload(sources),
      });
      if (!guest) onSaved();
      if (activeConversation.current !== conversation) return;
      setMessages((m) => [...m, { question: text, ...response }]);
      setQuestion("");
    } catch (e) {
      if (activeConversation.current === conversation)
        setError((e as Error).message);
    } finally {
      if (activeConversation.current === conversation) setBusy(false);
    }
  }
  return (
    <>
      <Title
        title="Document assistant"
        description="Ask naturally. Get answers grounded in your documents."
      >
        <button className="btn secondary" disabled={busy} onClick={onNew}>
          <Plus size={16} />
          New conversation
        </button>
      </Title>
      <DocumentSources
        label="Answer from"
        value={sources}
        disabled={busy}
        onChange={(value) => {
          setSources(value);
          setError("");
        }}
      />
      <div className="assistant-layout">
        <section className="panel chat-panel">
          <div className="chat-top">
            <span className="assistant-avatar">
              <Sparkles size={20} />
            </span>
            <div>
              <strong>Enclave assistant</strong>
              <small>Answers with document references.</small>
            </div>
          </div>
          <div className="messages" aria-live="polite">
            {!guest && loaded !== conversation ? (
              error ? (
                <button
                  className="btn secondary"
                  onClick={() => window.location.reload()}
                >
                  Reload conversation
                </button>
              ) : (
                <p role="status">Loading conversation…</p>
              )
            ) : !messages.length && !busy ? (
              <div className="chat-welcome">
                <span className="welcome-spark">
                  <Sparkles size={32} />
                </span>
                <h2>Ask about your documents</h2>
                <p>Choose a document or search your entire library.</p>
                <div className="suggestions">
                  {[
                    "What are the payment terms?",
                    "Summarize the key obligations",
                    "How many documents are there?",
                  ].map((q) => (
                    <button
                      key={q}
                      disabled={sources?.length === 0}
                      onClick={() => ask(q)}
                    >
                      {q}
                      <ArrowUpRight size={15} />
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m, i) => (
                <React.Fragment key={m.id || i}>
                  <div className="user-message">{m.question}</div>
                  <div className="assistant-message">
                    <Sparkles size={19} />
                    <div>
                      <p>
                        {m.answer.split(/(\[\d+\])/g).map((part, index) => {
                          const citation = m.citations.find(
                            (c) => part === "[" + c.number + "]",
                          );
                          return citation ? (
                            <Link
                              className="inline-citation"
                              key={index}
                              to={
                                "/documents/" +
                                citation.document_id +
                                "?page=" +
                                citation.page
                              }
                            >
                              {part}
                            </Link>
                          ) : (
                            part
                          );
                        })}
                      </p>
                      {m.warning && <small>{m.warning}</small>}
                      <div className="citations">
                        {m.citations.map((c) => (
                          <Link
                            key={c.number}
                            to={`/documents/${c.document_id}?page=${c.page}`}
                          >
                            [{c.number}] {c.filename} · p. {c.page}
                            <ArrowUpRight size={12} />
                          </Link>
                        ))}
                      </div>
                      <small className="answer-mode">
                        {m.mode === "database"
                          ? "Calculated directly from MongoDB"
                          : m.mode === "gemini"
                            ? "Gemini · retrieved evidence"
                            : m.mode.replaceAll("_", " ")}
                      </small>
                    </div>
                  </div>
                </React.Fragment>
              ))
            )}
            {busy && (
              <div className="assistant-message">
                <LoaderCircle size={18} className="spin" />
                Finding evidence in your documents…
              </div>
            )}
          </div>
          <ErrorBox message={error} />
          <form
            className="chat-compose"
            onSubmit={(e) => {
              e.preventDefault();
              void ask();
            }}
          >
            <textarea
              value={question}
              maxLength={2000}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask about your documents…"
              aria-label="Your question"
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  void ask();
                }
              }}
            />
            <button
              className="btn"
              disabled={
                busy ||
                (!guest && loaded !== conversation) ||
                !question.trim() ||
                sources?.length === 0
              }
              aria-label="Send question"
            >
              <Send size={19} />
            </button>
          </form>
          <p className="chat-disclaimer">
            AI can make mistakes. Check the source documents for important
            details.
          </p>
        </section>
        <aside className="panel scope-panel">
          <div className="panel-heading">
            <h2>
              <Database size={17} />
              Assistant settings
            </h2>
          </div>
          <div className="scope-content">
            <label className="operation-label">
              Answer method
              <select
                value={operation}
                onChange={(e) => setOperation(e.target.value)}
              >
                <option value="answer">AI with document sources</option>
                <option value="count">Count documents (database)</option>
                <option value="invoice_total">Invoice totals (database)</option>
              </select>
            </label>
            <button
              className="filter-button"
              onClick={() => setShowFilters(!showFilters)}
            >
              <SlidersHorizontal size={15} />
              Metadata filters
            </button>
            {showFilters && <Filters value={filters} onChange={setFilters} />}
            <div className="scope-note">
              <ShieldCheck size={18} />
              <p>
                Only a small selection of relevant passages is sent to Gemini.
                Originals stay in your library.
              </p>
            </div>
          </div>
        </aside>
      </div>
    </>
  );
}

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter>
      <AccountEvents />
      <Routes>
        <Route path="/" element={<Home />} />
        {["/signin", "/signup", "/recover"].map((path) => (
          <Route key={path} path={path} element={<AccountForm key={path} />} />
        ))}
        <Route
          path="*"
          element={
            <RequireAccount>
              {(email, guest) => <Workspace email={email} guest={guest} />}
            </RequireAccount>
          }
        />
      </Routes>
    </BrowserRouter>
  </React.StrictMode>,
);
