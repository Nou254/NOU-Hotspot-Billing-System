'use client';

/** I34 — Payment channels
 *  Route: /settings/payments
 *  Application: isp-admin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/19-isp-administration.md
 *
 *  Lets the ISP configure the payment channels the subscribers can use
 *  (mock payment provider, central Daraja, card). Renders the I34a state
 *  when there are no configured channels.
 */ export default function Page() {

  const channels = [
    {
      id: 'pesa-mock',
      name: 'M-Pesa (mock)',
      description: 'Mock M-Pesa STK Push for local verification.',
      status: 'active',
      config: { mode: 'mock', sandbox: true },
    },
    {
      id: 'pesa',
      name: 'M-Pesa (Daraja)',
      description: 'Central/direct Daraja integration.',
      status: 'inactive',
      config: { mode: 'live', sandbox: false },
    },
  ];

  const toggle = (id: string) => {
    // The real controller persists the activation; this scaffold just flips
    // the saved state for a static preview.
  };

  const mockActive = channels.some((c) => c.id === 'pesa-mock' && c.status === 'active');

  return (
    <main data-screen="I34">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/settings">Settings</a>
          <span className="breadcrumb__sep">/</span>
          <span>Payment channels</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Payments</p>
          <h1 className="app-shell__title">Payment channels</h1>
          <p className="app-shell__desc">
            Choose where subscribers pay. The mock M-Pesa channel is enabled by
            default and is the only channel usable in local verification.
          </p>
        </header>

        {channels.length === 0 ? (
          // ── I34a: no configured channels ────────────────────────────────
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">◎</span>
            <p className="empty-state__title">No payment channels configured</p>
            <p className="empty-state__detail">
              Add a channel so subscribers can pay for packages and renewals.
              The mock channel works in local verification.
            </p>
            <a className="empty-state__action btn btn--primary" href="/settings/payments/add">
              Add channel
            </a>
          </div>
        ) : (
          <div className="card">
            <div className="data-table">
              <table>
              <thead>
                <tr>
                  <th>Channel</th>
                  <th>Description</th>
                  <th>Status</th>
                  <th className="nowrap">Actions</th>
                </tr>
              </thead>
              <tbody>
                {channels.map((ch) => (
                  <tr key={ch.id}>
                    <td>
                      <div className="data-table__link">{ch.name}</div>
                    </td>
                    <td>{ch.description}</td>
                    <td>
                      <label className="switch">
                        <input
                          type="checkbox"
                          checked={ch.status === 'active'}
                          onChange={() => toggle(ch.id)}
                        />
                        <span className="switch-track" />
                      </label>
                    </td>
                    <td className="nowrap">
                      {ch.id === 'pesa-mock' && ch.status === 'active' ? (
                        <button className="btn btn--ghost btn--sm">Configure</button>
                      ) : (
                        <a className="btn btn--ghost btn--sm" href={`/settings/payments/${ch.id}`}>
                          Configure
                        </a>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
              </table>
            </div>
          </div>
        )}

        {mockActive && (
          <section className="card">
            <h3 className="card__title">Mock payment server</h3>
            <p className="card__desc">
              The mock payment provider is available on the local stack.
              Callbacks, failures and transactions can be triggered from its
              dashboard.
            </p>
            <div className="app-form__actions">
              <a className="btn btn--ghost" href="http://localhost:9100/dashboard" target="_blank" rel="noreferrer">
                Open mock payment dashboard
              </a>
            </div>
          </section>
        )}
      </div>
    </main>
  );
}
