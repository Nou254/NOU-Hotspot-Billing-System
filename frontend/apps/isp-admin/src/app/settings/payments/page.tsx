/** I34 — Payment channels
 *  Route: /settings/payments
 *  Application: isp-admin
 *  Specification: docs/screens/screen-inventory.md, docs/chapters/19-isp-administration.md
 *
 *  Lets the ISP configure the payment channels the subscribers can use
 *  (central Daraja, ISP Daraja, card). Renders the I34a state when there are
 *  no configured channels.
 */

import { serverApi } from "@nou/ui/src/server/api";
import { ChannelToggles } from "./channel-toggles";

export type PaymentChannel = {
  id: string;
  kind: string;
  display_name: string;
  shortcode: string | null;
  status: string;
  is_default: boolean;
};

const DESCRIPTIONS: Record<string, string> = {
  mpesa_paybill: "M-Pesa Paybill collected through the ISP's Daraja shortcode.",
  mpesa_till: "M-Pesa Buy Goods till number.",
  mpesa_send_money: "M-Pesa Send Money to the ISP's number.",
  bank_transfer: "Bank transfer reconciled against the statement.",
  card: "Card payments through the acquirer.",
  cash: "Cash collected at the shop, recorded by staff.",
};

export default async function Page() {
  const response = await serverApi<{ items: PaymentChannel[] }>(
    "isp/payment-channels",
  );
  const channels = response?.items ?? [];

  return (
    <main data-screen="I40">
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
            Choose where subscribers pay: central Daraja, ISP Daraja, or a card
            acquirer. Add a channel before inviting subscribers.
          </p>
        </header>

        {channels.length === 0 ? (
          // ── I34a: no configured channels ────────────────────────────────
          <div className="empty-state">
            <span className="empty-state__icon" aria-hidden="true">◎</span>
            <p className="empty-state__title">No payment channels configured</p>
            <p className="empty-state__detail">
              Add a channel so subscribers can pay for packages and renewals.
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
                    <th>Offered</th>
                    <th className="nowrap">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {channels.map((channel) => (
                    <tr key={channel.id}>
                      <td>
                        <div className="data-table__link">
                          {channel.display_name}
                          {channel.is_default ? " (default)" : ""}
                        </div>
                      </td>
                      <td>
                        {DESCRIPTIONS[channel.kind] ??
                          `Payments through ${channel.kind.replace(/_/g, " ")}.`}
                      </td>
                      <td>
                        <ChannelToggles
                          channelId={channel.id}
                          name={channel.display_name}
                          enabled={channel.status === "verified"}
                        />
                      </td>
                      <td className="nowrap">
                        <a
                          className="btn btn--ghost btn--sm"
                          href={`/settings/payments/${channel.id}`}
                        >
                          Configure
                        </a>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </main>
  );
}
