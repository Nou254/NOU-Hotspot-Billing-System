"use client";

import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Icon } from "@nou/ui/src/components/icon";

/** P2 — ISP self-service signup
 *  Route: /signup
 *  Application: public
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/20-the-n-o-u-superadmin.md
 *
 *  The self-serve signup for new ISP tenants. Captures the business name,
 *  contact details, the operating currency and the role, and creates the
 *  tenant plus the first staff member. Renders the P2a (already a tenant)
 *  state when the email matches an existing tenant.
 */

type Created = { tenant_id: string; subdomain: string };

function slugify(value: string): string {
  return value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 31);
}

function SignupForm() {
  const searchParams = useSearchParams();
  const [ready, setReady] = useState(false);
  const [created, setCreated] = useState<Created | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [business, setBusiness] = useState("");
  const [subdomain, setSubdomain] = useState("");
  const [ownerName, setOwnerName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");

  const suggestedSubdomain = subdomain || slugify(business);

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const response = await fetch("/api/public/signup", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          organisation: business,
          subdomain: suggestedSubdomain,
          email,
          phone,
          owner_name: ownerName,
          password,
        }),
      });
      if (!response.ok) {
        const data = (await response.json()) as { detail?: string };
        setError(data.detail ?? "We could not create the account.");
        return;
      }
      const data = (await response.json()) as Created;
      setCreated(data);
      setReady(true);
    } catch {
      setError("We could not reach the service. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  if (ready) {
    return (
      <main data-screen="P2" id="main-content" className="site-main">
        <div className="app-shell__content">
          <div className="breadcrumb">
            <a href="/">Home</a>
            <span className="breadcrumb__sep">/</span>
            <span>Next steps</span>
          </div>
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">
              <Icon name="mail" />
            </span>
            <p className="empty-state__title">Your tenant is ready</p>
            <p className="empty-state__detail">
              Sign in at the ISP admin console with the email and password you
              just chose. Your tenant subdomain is{" "}
              <strong>{created?.subdomain ?? suggestedSubdomain}</strong>.
            </p>
            <a
              className="empty-state__action btn btn--primary"
              href={`http://localhost:3001/login?tenant=${
                created?.subdomain ?? suggestedSubdomain
              }`}
            >
              Go to the admin console
            </a>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main data-screen="P2" id="main-content" className="site-main">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/">Home</a>
          <span className="breadcrumb__sep">/</span>
          <span>Sign up</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Get started</p>
          <h1 className="app-shell__title">Create your ISP account</h1>
          <p className="app-shell__desc">
            Set up your tenant in minutes. You&lsquo;ll add staff and publish
            packages next.
          </p>
        </header>

        <form className="app-form flow-panel" method="post" onSubmit={submit}>
          <div className="flow-panel__step">
            <span className="flow-panel__step-icon" aria-hidden="true">1</span>
            <div className="flow-panel__step-body">
              <p className="flow-panel__step-title">Account type</p>
              <p className="flow-panel__step-desc">
                You are signing up as an ISP. This creates a tenant that buys
                services from N.O.U., and a staff account that can manage it.
              </p>
            </div>
          </div>

          {error ? (
            <p className="form-error" role="alert">
              {error}
            </p>
          ) : null}

          <div className="app-form__group">
            <label className="app-form__label" htmlFor="business">
              Business / ISP name
            </label>
            <input
              id="business"
              name="business"
              type="text"
              className="app-form__field"
              placeholder="e.g. SafariNet ISP"
              required
              minLength={2}
              maxLength={120}
              value={business}
              onChange={(event) => setBusiness(event.target.value)}
            />
          </div>

          <div className="app-form__group">
            <label className="app-form__label" htmlFor="subdomain">
              Portal subdomain
            </label>
            <input
              id="subdomain"
              name="subdomain"
              type="text"
              className="app-form__field"
              placeholder={slugify(business) || "safarinet"}
              pattern="[a-z0-9-]{3,31}"
              value={suggestedSubdomain}
              onChange={(event) => setSubdomain(event.target.value)}
            />
          </div>

          <div className="app-form__group">
            <label className="app-form__label" htmlFor="owner">
              Your name
            </label>
            <input
              id="owner"
              name="owner"
              type="text"
              className="app-form__field"
              placeholder="Full name"
              required
              minLength={2}
              value={ownerName}
              onChange={(event) => setOwnerName(event.target.value)}
            />
          </div>

          <div className="app-form__group">
            <label className="app-form__label" htmlFor="email">
              Contact email
            </label>
            <input
              id="email"
              name="email"
              type="email"
              className="app-form__field"
              placeholder="admin@safarinet.co.ke"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </div>

          <div className="app-form__group">
            <label className="app-form__label" htmlFor="phone">
              Contact phone
            </label>
            <input
              id="phone"
              name="phone"
              type="tel"
              className="app-form__field"
              placeholder="+254 7XX XXX XXX"
              required
              value={phone}
              onChange={(event) => setPhone(event.target.value)}
            />
          </div>

          <div className="app-form__group">
            <label className="app-form__label" htmlFor="password">
              Password
            </label>
            <input
              id="password"
              name="password"
              type="password"
              className="app-form__field"
              minLength={8}
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </div>

          <div className="app-form__actions">
            <button type="submit" className="btn btn--primary" disabled={submitting}>
              {submitting ? "Creating account…" : "Create account"}
            </button>
          </div>
        </form>
      </div>
    </main>
  );
}

// ``useSearchParams`` needs a Suspense boundary so the shell can still be
// prerendered while the query-dependent form renders on the client.
export default function Page() {
  return (
    <Suspense fallback={null}>
      <SignupForm />
    </Suspense>
  );
}
