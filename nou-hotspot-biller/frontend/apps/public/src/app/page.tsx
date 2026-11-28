/**
 * P1 — Platform landing
 * Route: /
 * Application: public
 * Specification: docs/screens/screen-inventory.md (D02 register),
 *   frontend.txt Part 7 (R7.4 shared visual system, distinct layouts),
 *   Part 8 (tenant branding boundaries), Part 9 (performance budgets).
 *
 * The company home screen. Alignment and section rhythm follow the reference
 * public site: top bar, sticky header, hero, social band, four-column news
 * grid, platform tour, notice board, partners and footer. The palette is the
 * platform's own (Ocean Blue in the light theme, Black and Gold in the dark
 * theme), resolved from semantic tokens only.
 */

import { Icon } from '@nou/ui/src/components/icon';

import { HeroSlider } from '../components/hero-slider';

const SLIDES = [
  {
    kicker: 'Hotspot billing',
    title: 'Bill every hotspot. Get paid in minutes.',
    body: 'Packages, vouchers, renewals and M-Pesa collections for Kenyan ISPs, in one console your staff already understand.',
    primary: { href: '/signup', label: 'Create your ISP account' },
    secondary: { href: '/#platform', label: 'See how it works' },
  },
  {
    kicker: 'Subscriber self-service',
    title: 'Your subscribers top up without calling support.',
    body: 'A captive portal that sells the package, takes the payment and brings the subscriber online while the prompt is still on their phone.',
    primary: { href: '/#packages', label: 'Explore packages' },
    secondary: { href: '/#coverage', label: 'Where it runs' },
  },
  {
    kicker: 'Built for the Kenyan market',
    title: 'Prices in shillings. Receipts that reconcile.',
    body: 'Two separate ledgers, verbatim tax identity on every receipt, and grace periods that follow the state machine instead of the spreadsheet.',
    primary: { href: '/signup', label: 'Start free trial' },
    secondary: { href: '/#support', label: 'Talk to the team' },
  },
];

const NEWS = [
  {
    tag: 'Platform',
    code: 'Release 1.4',
    title: 'M-Pesa reconciliation now retries in the background',
    body: 'A callback that arrives late no longer leaves the subscriber in limbo. The queue re-checks the transaction and settles it.',
  },
  {
    tag: 'Billing',
    code: 'Ledgers',
    title: 'Subscriber collections and platform fees stay separate',
    body: 'The revenue report never mixes the ISP collections with the N.O.U. fees, so the tenant statement reproduces from the ledger.',
  },
  {
    tag: 'Operations',
    code: 'Provisioning',
    title: 'Router adapters for MikroTik and RADIUS',
    body: 'The provisioning queue applies the package to the router, and failures land in a queue your staff can see and retry.',
  },
  {
    tag: 'Security',
    code: 'Isolation',
    title: 'Per-tenant schemas, verified on every request',
    body: 'Tenant isolation is enforced in the session factory, the query layer, the API and the audit trail rather than in review.',
  },
];

const NOTICES = [
  { title: 'Grace period defaults to 48 hours', detail: 'Configurable per package' },
  { title: 'Voucher batches print as a single PDF', detail: 'Up to 500 codes per batch' },
  { title: 'Subscriber import accepts CSV', detail: 'Validated before anything is written' },
  { title: 'Enforcement reminders run daily', detail: 'Non-payment notices to tenants' },
];

const PARTNERS = ['SafariNet', 'M-Pesa Daraja', 'MikroTik', 'FreeRADIUS', 'KES only'];

export default function Page() {
  return (
    <>
      <main className="site-main" data-screen="P1" id="main-content">
        <HeroSlider slides={SLIDES} />

        <section className="social-cta">
          <div className="container two-col">
            <div className="social">
              <h3>Follow platform updates</h3>
              <div className="social__icons">
                <a href="/#news" aria-label="Platform news">
                  News
                </a>
                <a href="/#status" aria-label="Service status">
                  Status
                </a>
                <a href="/#support" aria-label="Support">
                  Support
                </a>
                <a href="/privacy" aria-label="Privacy">
                  Privacy
                </a>
              </div>
            </div>
            <div className="cta">
              <a className="cta__link" href="/signup">
                Create your ISP account
                <Icon name="chevron-right" size={16} />
              </a>
            </div>
          </div>
        </section>

        <section className="section" id="news">
          <div className="container">
            <div className="section-header">
              <div>
                <h2>Latest from the platform</h2>
                <p className="section-header__lede">
                  What changed for the ISPs running their billing on N.O.U.
                </p>
              </div>
              <a className="view-more" href="/#platform">
                View more
                <Icon name="chevron-right" size={14} />
              </a>
            </div>

            <div className="news-grid">
              {NEWS.map((item) => (
                <article className="news-card" key={item.title}>
                  <div className="news-card__banner">
                    <span>{item.code}</span>
                  </div>
                  <div className="news-card__body">
                    <span className="news-tag">{item.tag}</span>
                    <h3>{item.title}</h3>
                    <p>{item.body}</p>
                    <a className="read-more" href="/#platform">
                      Read more
                    </a>
                  </div>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section className="section" id="platform">
          <div className="container two-col">
            <div className="tour">
              <h3>One platform, four applications</h3>
              <div className="tour__list">
                <div className="tour__item">
                  <span className="tour__icon" aria-hidden="true">
                    <Icon name="shield" size={18} />
                  </span>
                  <div>
                    <h4>Captive portal</h4>
                    <p>
                      The subscriber buys a package or redeems a voucher before
                      the network lets them through.
                    </p>
                  </div>
                </div>
                <div className="tour__item">
                  <span className="tour__icon" aria-hidden="true">
                    <Icon name="check" size={18} />
                  </span>
                  <div>
                    <h4>Customer portal</h4>
                    <p>
                      Renewals, receipts, devices and support, built for the
                      phone first.
                    </p>
                  </div>
                </div>
                <div className="tour__item">
                  <span className="tour__icon" aria-hidden="true">
                    <Icon name="info" size={18} />
                  </span>
                  <div>
                    <h4>ISP admin and superadmin</h4>
                    <p>
                      Packages, subscribers, provisioning and revenue for the
                      ISP, and tenant enforcement for the platform.
                    </p>
                  </div>
                </div>
              </div>
            </div>

            <a className="newsletter-card" href="/signup">
              <div>
                <p className="newsletter-card__label">Onboarding</p>
                <h3>Bring your first 100 subscribers in a day</h3>
                <p>
                  Import the subscriber list, publish the packages and connect
                  the router. The billing starts on the first payment.
                </p>
              </div>
              <span className="view-more">
                Start onboarding
                <Icon name="chevron-right" size={14} />
              </span>
            </a>
          </div>
        </section>

        <section className="section" id="packages">
          <div className="container three-col">
            <a className="banner-card" href="/signup">
              <span className="banner-card__kicker">Packages</span>
              <h3>Hourly, daily, weekly and monthly</h3>
              <p>
                Set the price, the speed cap, the data cap and the validity.
                Publish once and sell everywhere.
              </p>
            </a>

            <a className="banner-card" href="/#coverage">
              <span className="banner-card__kicker">Collections</span>
              <h3>M-Pesa STK push to the subscriber phone</h3>
              <p>
                The prompt arrives while the subscriber is still on the portal.
                Verified callbacks activate the subscription.
              </p>
            </a>

            <div className="notice-board">
              <h3>Platform notes</h3>
              <div className="notice-board__list">
                {NOTICES.map((notice) => (
                  <a className="notice-item" href="/#support" key={notice.title}>
                    <h4>{notice.title}</h4>
                    <p>{notice.detail}</p>
                  </a>
                ))}
              </div>
            </div>
          </div>
        </section>

        <section className="section" id="coverage">
          <div className="container two-col">
            <div>
              <div className="section-header">
                <div>
                  <h2>Runs on the network you already have</h2>
                  <p className="section-header__lede">
                    MikroTik, FreeRADIUS or the vendor adapter you write
                    against the provisioning contract.
                  </p>
                </div>
              </div>
              <p style={{ color: 'var(--color-text-secondary)', maxWidth: '58ch' }}>
                The platform provisions through an adapter, so the billing
                outlives the router. Package changes, suspensions and
                reactivations are queued, retried and audited instead of
                applied by hand.
              </p>
            </div>

            <div className="tour" id="status">
              <h3>Service status</h3>
              <div className="tour__list">
                <div className="tour__item">
                  <span className="tour__icon" aria-hidden="true">
                    <Icon name="check" size={18} />
                  </span>
                  <div>
                    <h4>API and billing</h4>
                    <p>Operational. Payments settle on callback.</p>
                  </div>
                </div>
                <div className="tour__item">
                  <span className="tour__icon" aria-hidden="true">
                    <Icon name="check" size={18} />
                  </span>
                  <div>
                    <h4>Captive portal</h4>
                    <p>Operational on all five applications.</p>
                  </div>
                </div>
                <div className="tour__item">
                  <span className="tour__icon" aria-hidden="true">
                    <Icon name="clock" size={18} />
                  </span>
                  <div>
                    <h4>Scheduled maintenance</h4>
                    <p>Database jobs run nightly between 01:00 and 03:00 EAT.</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section className="section partners">
          <div className="container">
            <h3 className="partners__title">Built for</h3>
            <div className="partner-logos">
              {PARTNERS.map((partner) => (
                <span className="partner-chip" key={partner}>
                  {partner}
                </span>
              ))}
            </div>
          </div>
        </section>

        <section className="section" id="support">
          <div className="container two-col">
            <div>
              <h2>Talk to the team</h2>
              <p
                style={{
                  marginTop: 'var(--space-3)',
                  color: 'var(--color-text-secondary)',
                  maxWidth: '54ch',
                }}
              >
                Onboarding, migration from a spreadsheet, or a question about
                how the ledgers separate. We answer in business hours, East
                Africa Time.
              </p>
            </div>
            <div className="card">
              <h3 className="card__title">Support channels</h3>
              <ul style={{ display: 'grid', gap: 'var(--space-3)' }}>
                <li>
                  <a className="view-more" href="mailto:support@nou.ke">
                    support@nou.ke
                  </a>
                </li>
                <li>
                  <a className="view-more" href="tel:+254700000000">
                    +254 700 000 000
                  </a>
                </li>
                <li>
                  <a className="view-more" href="/signup">
                    Create an ISP account
                    <Icon name="chevron-right" size={14} />
                  </a>
                </li>
              </ul>
            </div>
          </div>
        </section>
      </main>
    </>
  );
}
