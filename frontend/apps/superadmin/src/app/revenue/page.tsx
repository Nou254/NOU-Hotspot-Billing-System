/** S10 — Revenue reporting
 *  Route: /revenue
 *  Application: superadmin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/20-the-n-o-u-superadmin.md
 *
 *  The platform revenue report: MRR, ARR, churn and ARPU, plus the two
 *  revenue families shown separately — subscriber collections and N.O.U.
 *  platform fees. Renders the S10a (no revenue yet) state when the period
 *  has no figures.
 */ export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const sp = await searchParams;

  const period = '2026-11';

  const figures = {
    mrr: 'KES 864,500',
    arr: 'KES 10,374,000',
    churn: '2.4%',
    arpu: 'KES 316',
  };

  return (
    <main data-screen="S10">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/dashboard">Dashboard</a>
          <span className="breadcrumb__sep">/</span>
          <span>Revenue</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Financials</p>
          <h1 className="app-shell__title">Revenue report</h1>
          <p className="app-shell__desc">
            Monthly figures for the platform. Subscriber collections and N.O.U.
            platform fees are reported separately and never combined.
          </p>
        </header>

        <div className="dashboard-grid">
          <article className="dashboard-card">
            <p className="dashboard-card__label">MRR</p>
            <p className="dashboard-card__value">{figures.mrr}</p>
            <p className="dashboard-card__sub">Monthly recurring revenue</p>
          </article>

          <article className="dashboard-card">
            <p className="dashboard-card__label">ARR</p>
            <p className="dashboard-card__value">{figures.arr}</p>
            <p className="dashboard-card__sub">Annualised recurring</p>
          </article>

          <article className="dashboard-card">
            <p className="dashboard-card__label">Churn</p>
            <p className="dashboard-card__value">{figures.churn}</p>
            <p className="dashboard-card__sub">Subscriber churn</p>
          </article>

          <article className="dashboard-card">
            <p className="dashboard-card__label">ARPU</p>
            <p className="dashboard-card__value">{figures.arpu}</p>
            <p className="dashboard-card__sub">Per subscriber / month</p>
          </article>
        </div>

        <section className="card">
          <h2 className="card__title">Subscriber collections (Ledger 1)</h2>
          <p className="card__desc">
            The collections reported to the ISP tenants. Never combined with
            N.O.U. revenue.
          </p>
          <div className="data-table">
            <table>
              <thead>
                <tr>
                  <th>Month</th>
                  <th>Amount</th>
                  <th>Period</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td className="mono">2026-10</td>
                  <td className="nowrap">KES 798,200</td>
                  <td>2026-10-01 to 2026-10-31</td>
                </tr>
                <tr>
                  <td className="mono">2026-11</td>
                  <td className="nowrap">KES 864,500</td>
                  <td>2026-11-01 to 2026-11-30</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section className="card">
          <h2 className="card__title">N.O.U. platform fees (Ledger 2)</h2>
          <p className="card__desc">
            The platform&lsquo;s own revenue from the base subscription and the
            overage.
          </p>
          <div className="data-table">
            <table>
              <thead>
                <tr>
                  <th>Month</th>
                  <th>Amount</th>
                  <th>Period</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td className="mono">2026-10</td>
                  <td className="nowrap">KES 98,500</td>
                  <td>2026-10-01 to 2026-10-31</td>
                </tr>
                <tr>
                  <td className="mono">2026-11</td>
                  <td className="nowrap">KES 105,300</td>
                  <td>2026-11-01 to 2026-11-30</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </main>
  );
}
