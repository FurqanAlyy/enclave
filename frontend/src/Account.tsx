import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api, post } from "./api";
import { Copy, KeyRound, LockKeyhole } from "lucide-react";
import { Wordmark } from "./Design";

type Account = { email: string | null; guest?: boolean; recovery_key?: string };
const accountEvent = "docuvault-account-change";

export function announceAccountChange() {
  localStorage.setItem(accountEvent, crypto.randomUUID());
}

export function AccountEvents() {
  useEffect(() => {
    const changed = (e: StorageEvent) => {
      if (e.key === accountEvent) window.location.reload();
    };
    const restored = (event: PageTransitionEvent) => {
      if (event.persisted) window.location.reload();
    };
    window.addEventListener("pageshow", restored);
    window.addEventListener("storage", changed);
    return () => {
      window.removeEventListener("pageshow", restored);
      window.removeEventListener("storage", changed);
    };
  }, []);
  return null;
}

export function GuestEntry({ next = "/workspace" }: { next?: string }) {
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function enter() {
    setBusy(true);
    setError("");
    try {
      await post<Account>("/auth/guest", {});
      announceAccountChange();
      navigate(next);
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }
  return (
    <div className="guest-entry">
      <button
        type="button"
        disabled={busy}
        className="btn secondary"
        onClick={enter}
      >
        {busy ? "Opening workspace…" : "Continue as guest"}
      </button>
      {error && <p role="alert">{error}</p>}
    </div>
  );
}

export function RequireAccount({
  children,
}: {
  children: (email: string, guest: boolean) => ReactNode;
}) {
  const [identity, setIdentity] = useState<Account>();
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    api<Account>("/auth/me")
      .then((account) => {
        if (active) setIdentity(account);
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, []);
  if (identity)
    return children(
      identity.email || "Guest workspace",
      identity.guest === true,
    );
  return (
    <main className="account-page">
      <Wordmark />
      <p role="status">{error || "Opening your workspace…"}</p>
      {error && (
        <button className="enter" onClick={() => window.location.reload()}>
          Try again
        </button>
      )}
    </main>
  );
}

export function SignOut({
  email,
  guest = false,
}: {
  email: string;
  guest?: boolean;
}) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function leave() {
    setBusy(true);
    try {
      await post("/auth/signout", {});
      announceAccountChange();
      window.location.replace("/");
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }
  return (
    <div className="account-controls">
      <small>{email}</small>
      <button disabled={busy} onClick={leave}>
        {guest ? "End guest session" : "Sign out"}
      </button>
      {error && <p role="alert">{error}</p>}
    </div>
  );
}

export function AccountForm() {
  const { pathname, search } = useLocation();
  const navigate = useNavigate();
  const signup = pathname === "/signup",
    recover = pathname === "/recover";
  const target = new URLSearchParams(search).get("next") || "/workspace";
  const next =
    /^\/(workspace|upload|library|search|assistant|documents\/[a-f\d]{24})(\?[^#]*)?$/.test(
      target,
    )
      ? target
      : "/workspace";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [key, setKey] = useState("");
  const [copyStatus, setCopyStatus] = useState("");
  const [issued, setIssued] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const result = await post<Account>("/auth" + pathname, {
        email,
        password,
        ...(recover ? { recovery_key: key } : {}),
      });
      setPassword("");
      setKey("");
      announceAccountChange();
      if (result.recovery_key) setIssued(result.recovery_key);
      else navigate(next, { replace: true });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="account-page">
      <Wordmark />
      <main className="account-form">
        <span className="account-symbol">
          {issued || recover ? (
            <KeyRound size={22} />
          ) : (
            <LockKeyhole size={22} />
          )}
        </span>
        {issued ? (
          <>
            <h1>Save your recovery key</h1>
            <p>
              Keep this key in your password manager. You’ll need it to reset
              your password if you lose access.
            </p>
            <output className="recovery-key">{issued}</output>
            <button
              className="btn secondary"
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(issued);
                  setCopyStatus("Copied to clipboard.");
                } catch {
                  setCopyStatus("Select and copy the key above.");
                }
              }}
            >
              <Copy size={15} /> Copy recovery key
            </button>
            <p role="status">{copyStatus}</p>
            <button
              className="primary-link"
              onClick={() => navigate(next, { replace: true })}
            >
              I’ve saved my key. Continue
            </button>
          </>
        ) : (
          <>
            <h1>
              {signup
                ? "Create your account"
                : recover
                  ? "Recover your account"
                  : "Sign in"}
            </h1>
            <p>
              {signup
                ? "Start a private document library."
                : recover
                  ? "Use the recovery key you saved when you created your account."
                  : "Open your document library."}
            </p>
            <form onSubmit={submit}>
              <label>
                Email address
                <input
                  type="email"
                  autoComplete="username"
                  required
                  maxLength={254}
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </label>
              {recover && (
                <label>
                  Recovery key
                  <input
                    required
                    autoComplete="off"
                    value={key}
                    onChange={(e) => setKey(e.target.value)}
                  />
                </label>
              )}
              <label>
                {recover ? "New password" : "Password"}
                <input
                  type="password"
                  required
                  minLength={signup || recover ? 12 : 1}
                  maxLength={256}
                  autoComplete={
                    signup || recover ? "new-password" : "current-password"
                  }
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </label>
              {(signup || recover) && (
                <small>Use at least 12 characters.</small>
              )}
              {error && (
                <p className="notice error" role="alert">
                  {error}
                </p>
              )}
              <button className="primary-link" disabled={busy}>
                {busy
                  ? "Please wait…"
                  : signup
                    ? "Create account"
                    : recover
                      ? "Reset password"
                      : "Sign in"}
              </button>
            </form>
            {!recover && <GuestEntry next={next} />}
            <div className="account-links">
              {!signup && !recover && (
                <Link to={"/recover" + search}>Forgot password?</Link>
              )}
              {signup || recover ? (
                <Link to={"/signin" + search}>Back to sign in</Link>
              ) : (
                <Link to={"/signup" + search}>Create an account</Link>
              )}
            </div>
          </>
        )}
      </main>
    </div>
  );
}
