'use client';

/** I4 — Add router
 *  Route: /routers/add
 *  Application: isp-admin
 *  Specification: docs/chapters/11-router-enrollment-and-the-agent.md
 *
 *  Step 1 captures the router's identity; step 2 shows the one-line install
 *  command carrying a single-use enrollment token. The router dials out, so
 *  no inbound port is opened on either side.
 */

import { useState } from 'react';

type Stage = 'details' | 'enroll';

export default function Page() {
  const [stage, setStage] = useState<Stage>('details');
  const [serial, setSerial] = useState('');
  const [hostname, setHostname] = useState('');
  const [site, setSite] = useState('');
  const [token, setToken] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const create = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      const res = await fetch('/api/isp/routers', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ serial, hostname, site }),
      });

      if (!res.ok) {
        const data = (await res.json()) as { detail?: string };
        setError(data.detail ?? 'We could not create the enrollment token.');
        return;
      }

      const data = (await res.json()) as { enrollment_token: string };
      setToken(data.enrollment_token);
      setStage('enroll');
    } catch {
      setError('We could not reach the service. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  const command = `curl -fsSL https://app.nouhb.ke/agent/install.sh | sh -s -- --token ${token || '<enrollment-token>'}`;

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(command);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  return (
    <main data-screen="I10">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/routers">Routers</a>
          <span className="breadcrumb__sep">/</span>
          <span>Add router</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Network</p>
          <h1 className="app-shell__title">Enroll a router</h1>
          <p className="app-shell__desc">
            The router connects out to the platform. No port forwarding, no
            public IP, no inbound firewall rule.
          </p>
        </header>

        {error ? (
          <p className="form-error" role="alert">
            {error}
          </p>
        ) : null}

        {stage === 'details' ? (
          <form className="card app-form" onSubmit={create}>
            <h2 className="card__title">Router details</h2>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="serial">
                Serial number
              </label>
              <input
                className="app-form__field"
                id="serial"
                value={serial}
                onChange={(event) => setSerial(event.target.value)}
                placeholder="e.g. HEQ0812KLM"
                autoComplete="off"
                required
              />
              <p className="app-form__hint">
                Found on the router label or in its web console.
              </p>
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="hostname">
                Hostname
              </label>
              <input
                className="app-form__field"
                id="hostname"
                value={hostname}
                onChange={(event) => setHostname(event.target.value)}
                placeholder="e.g. westgate-edge-01"
                autoComplete="off"
                required
              />
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="site">
                Site (optional)
              </label>
              <input
                className="app-form__field"
                id="site"
                value={site}
                onChange={(event) => setSite(event.target.value)}
                placeholder="e.g. Westgate Mall, Nairobi"
              />
            </div>

            <div className="app-form__actions">
              <a className="btn btn--ghost" href="/routers">
                Cancel
              </a>
              <button type="submit" className="btn btn--primary" disabled={submitting}>
                {submitting ? 'Creating token…' : 'Create enrollment token'}
              </button>
            </div>
          </form>
        ) : (
          <section className="card app-form">
            <h2 className="card__title">Install the agent</h2>
            <p className="card__desc">
              Run this on the router. The token is single-use and expires in 30
              minutes.
            </p>

            <pre
              className="card__meta"
              style={{
                padding: 'var(--space-4)',
                background: 'var(--color-surface-sunken)',
                border: '1px solid var(--color-border-default)',
                borderRadius: 'var(--radius-sm)',
                overflowX: 'auto',
                fontFamily: 'var(--font-mono)',
                whiteSpace: 'pre-wrap',
                wordBreak: 'break-all',
              }}
            >
              {command}
            </pre>

            <div className="app-form__actions">
              <button type="button" className="btn btn--ghost" onClick={() => void copy()}>
                {copied ? 'Copied' : 'Copy command'}
              </button>
              <a className="btn btn--primary" href="/routers">
                Done
              </a>
            </div>

            <p className="app-form__hint">
              The router appears on the routers page within about 30 seconds of
              running the command.
            </p>
          </section>
        )}
      </div>
    </main>
  );
}
