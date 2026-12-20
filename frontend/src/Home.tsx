import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Check,
  FileText,
  ScanLine,
  Search,
  ListChecks,
  MessagesSquare,
  LockKeyhole,
  PanelRight,
  ArrowUpRight,
  Play,
  Menu,
  X,
} from "lucide-react";
import { GuestEntry } from "./Account";
import { Wordmark } from "./Design";
import { api } from "./api";
import "./home.css";

const fields = [
  ["Invoice number", "INV-2026-1042"],
  ["Invoice date", "Dec 1, 2026"],
  ["Due date", "Dec 31, 2026"],
  ["Total amount", "$1,250.00"],
] as const;

function InvoicePreview({
  selected,
  onSelect,
}: {
  selected: number;
  onSelect: (index: number) => void;
}) {
  const value = (i: number) => (
    <span className={i === selected ? "source-highlight" : ""}>
      {fields[i][1]}
    </span>
  );
  return (
    <figure className="demo-frame" id="demo" tabIndex={-1}>
      <figcaption>
        <span>
          <FileText size={16} /> Northstar invoice.pdf
        </span>
        <small>Sample workspace</small>
      </figcaption>
      <div className="demo-body">
        <div className="demo-desk">
          <article className="invoice-paper">
            <div className="invoice-brand">
              <span>✳</span> Northstar Studio
            </div>
            <h2>Invoice</h2>
            <div className="invoice-meta">
              <span>Invoice no.</span>
              {value(0)}
              <span>Issued</span>
              {value(1)}
            </div>
            <p className="billto">
              Billed to
              <br />
              <strong>Harbor Research Ltd</strong>
            </p>
            <div className="invoice-item">
              <b>Description</b>
              <b>Amount</b>
            </div>
            <div className="invoice-item">
              <span>Digitization services</span>
              <span>1,000.00</span>
            </div>
            <div className="invoice-item">
              <span>Archive setup</span>
              <span>250.00</span>
            </div>
            <div className="invoice-total">
              <b>Total due</b>
              {value(3)}
            </div>
            <div className="invoice-due">Payment due {value(2)}</div>
          </article>
          <small>Page 1 of 1</small>
        </div>
        <div className="demo-fields">
          <h3>
            <PanelRight size={15} /> Extracted fields
          </h3>
          {fields.map(([name, v], i) => (
            <button
              key={name}
              aria-pressed={selected === i}
              onClick={() => onSelect(i)}
            >
              <small>{name}</small>
              <strong>{v}</strong>
              <span>
                <Check size={12} /> Page 1
              </span>
            </button>
          ))}
        </div>
      </div>
    </figure>
  );
}

const features = [
  {
    title: "Search by meaning",
    text: "Find a clause even when the wording in your question differs from the document.",
    icon: Search,
  },
  {
    title: "Verify extracted details",
    text: "Select a field to trace the value to its source before you use it.",
    icon: ListChecks,
  },
  {
    title: "Ask with citations",
    text: "Ask across your library or focus on a single file. Open the page behind the answer.",
    icon: MessagesSquare,
  },
];
export default function Home() {
  const [signedIn, setSignedIn] = useState(false);
  const [guest, setGuest] = useState(false);
  const [selected, setSelected] = useState(3);
  const [feature, setFeature] = useState(0);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  useEffect(() => {
    let active = true;
    api<{ email: string | null; guest?: boolean }>("/auth/session")
      .then((r) => {
        if (active) {
          setSignedIn(!!r.email);
          setGuest(!!r.guest);
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);
  const enter = signedIn || guest ? "/workspace" : "/signup";
  return (
    <div className="home">
      <header className="site-header">
        <Wordmark />
        <button className="site-menu-toggle" aria-label={mobileNavOpen ? "Close navigation" : "Open navigation"} aria-expanded={mobileNavOpen} aria-controls="product-navigation" onClick={() => setMobileNavOpen(!mobileNavOpen)}>
          {mobileNavOpen ? <X size={20} /> : <Menu size={20} />}
        </button>
        <nav id="product-navigation" className={mobileNavOpen ? "open" : ""} aria-label="Product navigation">
          <a href="#product">Product</a>
          <a href="#how">How it works</a>
          <a href="#privacy">Privacy</a>
        </nav>
        <div>
          {!signedIn && <Link to="/signin">Sign in</Link>}
          <Link className="btn" to={enter}>
            {signedIn || guest ? "Open workspace" : "Get started"}{" "}
            <ArrowRight size={15} />
          </Link>
        </div>
      </header>
      <main className="site-main">
        <section className="landing-hero">
          <div className="hero-copy">
            <div className="section-label">
              <ScanLine size={16} /> Document intelligence
            </div>
            <h1>
              Your documents.
              <br />
              <span>Understood.</span>
            </h1>
            <p>
              Find the information that matters, verify every detail, and make
              your documents searchable.
            </p>
            <div className="hero-actions">
              <Link className="btn" to={enter}>
                {signedIn || guest
                  ? "Open your workspace"
                  : "Create your workspace"}{" "}
                <ArrowRight size={16} />
              </Link>
              <a
                className="demo-link"
                href="#demo"
                onClick={() => setSelected((selected + 1) % 4)}
              >
                <Play size={14} /> Explore the demo
              </a>
            </div>
            {!signedIn && !guest && (
              <div className="guest-offer">
                <GuestEntry />
                <small>Temporary files · No saved chat history</small>
              </div>
            )}
          </div>
          <InvoicePreview selected={selected} onSelect={setSelected} />
        </section>
        <section className="process-band" id="how">
          <h2>How it works</h2>
          <ol>
            {[
              "Upload your documents.",
              "Find and verify information.",
              "Ask questions with source citations.",
            ].map((t, i) => (
              <li key={t}>
                <span>0{i + 1}</span>
                {t}
              </li>
            ))}
          </ol>
        </section>
        <section className="feature-section" id="product">
          <div>
            <h2>Inside the workspace</h2>
            {features.map(({ title, text, icon: Icon }, i) => (
              <button
                className="feature-choice"
                key={title}
                aria-pressed={i === feature}
                onClick={() => setFeature(i)}
              >
                <Icon size={19} />
                <span>
                  <strong>{title}</strong>
                  {i === feature && <small>{text}</small>}
                </span>
                <ArrowRight size={15} />
              </button>
            ))}
          </div>
          <div className="feature-example" aria-live="polite">
            <div className="example-title">
              <FileText size={16} />{" "}
              {feature === 0
                ? "Search results"
                : feature === 1
                  ? "Field review"
                  : "Document assistant"}
              <small>Sample</small>
            </div>
            {feature === 0 ? (
              <>
                <div className="example-query">
                  <Search size={16} /> When can we end the agreement?
                </div>
                <b>Harbor contract.pdf</b>
                <blockquote>
                  “Either party may terminate with 14 days notice.”
                </blockquote>
                <small>Contract · Page 1</small>
              </>
            ) : feature === 1 ? (
              <>
                <small>Extracted amount</small>
                <h3>$1,250.00</h3>
                <blockquote>Total: USD 1,250.00</blockquote>
                <a href="#demo" onClick={() => setSelected(3)}>
                  View invoice source <ArrowUpRight size={14} />
                </a>
              </>
            ) : (
              <>
                <b>When is the invoice due?</b>
                <p>Payment is due December 31, 2026.</p>
                <a href="#demo" onClick={() => setSelected(2)}>
                  <FileText size={14} /> Northstar invoice.pdf · p. 1
                </a>
              </>
            )}
          </div>
        </section>
        <section className="privacy-strip" id="privacy">
          <LockKeyhole size={24} />
          <div>
            <h2>A private document library</h2>
            <p>
              Your account scopes your files, searches, and conversations. For
              AI answers, selected passages are shared with the configured
              model.
            </p>
          </div>
        </section>
        <section className="final-cta">
          <h2>Start with your first document.</h2>
          <Link className="btn" to={enter}>
            {signedIn || guest ? "Open workspace" : "Create your workspace"}{" "}
            <ArrowRight size={15} />
          </Link>
        </section>
      </main>
      <footer className="site-footer">
        <Wordmark />
        <a href="#privacy">Privacy</a>
        <Link to="/workspace">Workspace</Link>
      </footer>
    </div>
  );
}
