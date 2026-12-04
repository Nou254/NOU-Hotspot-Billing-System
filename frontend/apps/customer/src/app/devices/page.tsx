'use client';

/** CP10 — Devices
 *  Route: /devices
 *  Application: customer
 *  Specification: docs/chapters/18-the-customer-portal.md
 *
 *  Lists the devices signed in to the subscription and lets the subscriber
 *  revoke one immediately. CP10a renders when there are no devices.
 */

import { use, useState } from 'react';

type Device = {
  id: string;
  name: string;
  lastSeen: string;
  status: 'online' | 'offline';
  signal: string;
  current: boolean;
};

const INITIAL: Device[] = [
  {
    id: 'd1',
    name: 'iPhone 15 Pro',
    lastSeen: '2026-11-05 08:42 (EAT)',
    status: 'online',
    signal: 'Excellent',
    current: true,
  },
  {
    id: 'd2',
    name: 'Pixel 8 Pro',
    lastSeen: '2026-11-02 19:15 (EAT)',
    status: 'offline',
    signal: '—',
    current: false,
  },
];

export default function Page({ searchParams }: { searchParams: Promise<{ tenant?: string }> }) {
  const query = use(searchParams);
  const tenant = query.tenant ?? 'demo';

  const [devices, setDevices] = useState<Device[]>(INITIAL);
  const [error, setError] = useState<string | null>(null);

  const revoke = async (device: Device) => {
    if (device.current) {
      setError('This is the device you are using. You cannot disconnect it from here.');
      return;
    }

    setError(null);
    const res = await fetch(`/api/customer/devices/${device.id}`, {
      method: 'DELETE',
      headers: { 'x-tenant-slug': tenant },
    });

    if (!res.ok) {
      setError('We could not disconnect that device. Please try again.');
      return;
    }

    setDevices((current) => current.filter((entry) => entry.id !== device.id));
  };

  return (
    <main data-screen="CP7a">
      <div className="cp">
        <header className="cp__header">
          <p className="cp__kicker">Devices</p>
          <h1 className="cp__title">Where you are signed in</h1>
          <p className="cp__desc">
            Disconnect a device to sign it out immediately. This does not cancel
            your subscription.
          </p>
        </header>

        {error ? (
          <p className="cp__error" role="alert">
            {error}
          </p>
        ) : null}

        {devices.length === 0 ? (
          // ── CP10a: no devices ──────────────────────────────────────────
          <div className="cp__state cp__state--empty">
            <span aria-hidden="true">◎</span>
            <div>
              <strong>No devices signed in</strong>
              <p>
                A device appears here the first time it connects with your
                subscription.
              </p>
            </div>
          </div>
        ) : (
          <ul className="cp__device-list">
            {devices.map((device) => (
              <li className="cp__device" key={device.id}>
                <div className="cp__device-head">
                  <span className="cp__device-name">
                    {device.name}
                    {device.current ? ' (this device)' : ''}
                  </span>
                  <span className={`cp__device-status cp__device-status--${device.status}`}>
                    {device.status}
                  </span>
                </div>
                <p className="cp__device-meta">Last seen {device.lastSeen}</p>
                <p className="cp__device-meta">Signal {device.signal}</p>
                <button
                  type="button"
                  className="cp__device-revoke"
                  onClick={() => void revoke(device)}
                  aria-label={`Disconnect ${device.name}`}
                >
                  Disconnect
                </button>
              </li>
            ))}
          </ul>
        )}

        <div className="cp__actions">
          <a className="cp__link" href="/dashboard">
            Back to dashboard
          </a>
        </div>
      </div>
    </main>
  );
}
