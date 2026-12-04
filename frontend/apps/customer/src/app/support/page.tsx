/** CP9 — Support
 *  Route: /support
 *  Application: customer
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/18-the-customer-portal.md
 *
 *  The help desk: a short list of topics, a free-text issue, and the
 *  direct channels (phone, email, chat). No account action is required here;
 *  it is a front door into the support queue.
 */

import { serverApi } from "@nou/ui/src/server/api";

type CaptiveConfig = {
  tenant: { subdomain: string; name: string };
  branding: Record<string, unknown>;
};

const ISSUES = [
  { id: "no-internet", label: "No internet on my device" },
  { id: "slow", label: "My connection feels slow" },
  { id: "reconnect", label: "I need to reconnect my device" },
  { id: "billing", label: "Billing question" },
  { id: "voucher", label: "Voucher not working" },
];

function pick(source: Record<string, unknown>, keys: string[], fallback: string) {
  for (const key of keys) {
    const value = source[key];
    if (typeof value === "string" && value.trim()) return value;
  }
  return fallback;
}

export default async function Page() {
  const config = await serverApi<CaptiveConfig>("captive/config");
  const branding = config?.branding ?? {};
  const contact = {
    phone: pick(branding, ["support_phone", "phone", "contact_phone"], "+254 700 000 000"),
    email: pick(branding, ["support_email", "email", "contact_email"], "support@nouhb.ke"),
    hours: pick(branding, ["support_hours", "hours"], "Mon–Fri, 08:00–18:00 (EAT)"),
  };

  return (
    <main data-screen="CP11">
      <div className="cp">
        <header className="cp__header">
          <p className="cp__kicker">Help</p>
          <h1 className="cp__title">Contact us</h1>
        </header>

        <p className="cp__desc">
          We’re here to help. Pick a topic below or contact us directly.
        </p>

        <ul className="cp__issue-list">
          {ISSUES.map((issue) => (
            <li key={issue.id}>
              <a className="cp__issue" href={`/support?topic=${issue.id}`}>
                {issue.label}
              </a>
            </li>
          ))}
        </ul>

        <section className="cp__contact">
          <h2>Or get in touch directly</h2>
          <ul className="cp__contact-list">
            <li>
              <a href={`tel:${contact.phone.replace(/\s/g, "")}`}>
                <svg viewBox="0 0 24 24" className="cp__contact-icon" aria-hidden="true">
                  <path d="M6.6 2A2 2 0 0 0 4.2 4H7v16H4.2a2 2 0 0 0 0 4h.4a2 2 0 0 0 2-2V4a2 2 0 0 0-1.8-2z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  <path d="M18.3 4h1.4a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-1.4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  <path d="M15.8 8.4a1.8 1.8 0 1 1 0 3.6 1.8 1.8 0 0 1 0-3.6zM15.8 12a1.8 1.8 0 1 1 0 3.6 1.8 1.8 0 0 1 0-3.6z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                {contact.phone}
              </a>
            </li>
            <li>
              <a href={`mailto:${contact.email}`}>
                <svg viewBox="0 0 24 24" className="cp__contact-icon" aria-hidden="true">
                  <rect x="2" y="4" width="20" height="16" rx="2" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                  <path d="M22 4L12 13 2 4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                {contact.email}
              </a>
            </li>
            <li>
              <a href="https://my.nouhb.ke" target="_blank" rel="noreferrer">
                <svg viewBox="0 0 24 24" className="cp__contact-icon" aria-hidden="true">
                  <rect x="3" y="3" width="18" height="18" rx="2" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                  <path d="M12 8v8M8 12h8" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                </svg>
                Support portal
              </a>
            </li>
          </ul>
        </section>

        <p className="cp__foot">Hours: {contact.hours}</p>
      </div>
    </main>
  );
}
