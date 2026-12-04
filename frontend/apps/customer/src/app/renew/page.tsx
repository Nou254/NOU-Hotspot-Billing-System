/** CP4 — Renew subscription
 * Route: /renew
 * Application: customer
 * Specification: docs/chapters/18-the-customer-portal.md
 *
 * The renewal flow: show available packages, confirm selection and redirect
 * to payment.
 */

'use client';

import { useState, useEffect } from 'react';
import { apiFetch } from '@nou/ui/src/lib/api';
import { Button } from '@nou/ui/src/components/button';

function formatKes(minor: number): string {
  return `KSh ${(minor / 100).toLocaleString('en-KE', {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  })}`;
}

type Package = {
  id: string;
  code: string;
  name: string;
  price_minor: number;
  speed_down_kbps: number;
  billing_period_months: number;
};

type PackagesResponse = {
  items: Package[];
};

function PackageCard({ pkg, selected, onSelect }: {
  pkg: Package;
  selected: boolean;
  onSelect: (id: string) => void;
}) {
  return (
    <div
      className={`card${selected ? ' card--selected' : ''}`}
      style={{ cursor: 'pointer', borderColor: selected ? 'var(--color-action-primary)' : undefined }}
      onClick={() => onSelect(pkg.id)}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <p style={{ color: 'var(--color-text-muted)', fontSize: 'var(--font-size-sm)' }}>
            {pkg.code}
          </p>
          <h3 style={{ margin: 'var(--space-1) 0' }}>{pkg.name}</h3>
        </div>
        <span className={`badge badge--${selected ? 'info' : 'neutral'}`}>
          {selected ? 'Selected' : 'Option'}
        </span>
      </div>

      <dl style={{ marginTop: 'var(--space-3)', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-2)' }}>
        <div>
          <dt style={{ color: 'var(--color-text-muted)', fontSize: 'var(--font-size-xs)' }}>Monthly</dt>
          <dd className="mono" style={{ fontWeight: 'var(--font-weight-semibold)' }}>
            {formatKes(pkg.price_minor)}
          </dd>
        </div>
        <div>
          <dt style={{ color: 'var(--color-text-muted)', fontSize: 'var(--font-size-xs)' }}>Speed</dt>
          <dd className="mono">{(pkg.speed_down_kbps / 1000).toFixed(0)} Mbps</dd>
        </div>
      </dl>

      <p style={{ marginTop: 'var(--space-3)', fontSize: 'var(--font-size-sm)', color: 'var(--color-text-muted)' }}>
        {pkg.billing_period_months === 1 ? 'Monthly plan' :
         pkg.billing_period_months === 3 ? 'Quarterly plan' : 'Annual plan'}
      </p>
    </div>
  );
}

export default function Page({
  searchParams,
}: {
  searchParams: Promise<{ package?: string }>;
}) {
  const [packages, setPackages] = useState<PackagesResponse | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [selectedName, setSelectedName] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<PackagesResponse>('/v1/customer/packages')
      .then(setPackages)
      .catch(() => setPackages({ items: [] }));
  }, []);

  const items = packages?.items ?? [];

  return (
    <main data-screen="CP4">
      <div className="auth" style={{ maxWidth: 480, margin: 'var(--space-5) auto' }}>
        <header className="auth__header">
          <p className="auth__kicker">My account</p>
          <h1 className="auth__title">Renew your plan</h1>
          <p className="auth__desc">
            Choose a package to continue your internet service.
          </p>
        </header>

        {packages ? (
          <div style={{ marginTop: 'var(--space-5)', display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            {items.map((pkg) => (
              <PackageCard
                key={pkg.id}
                pkg={pkg}
                selected={selected === pkg.id}
                onSelect={(id) => {
                  setSelected(id);
                  setSelectedName(pkg.name);
                }}
              />
            ))}
          </div>
        ) : (
          <p style={{ textAlign: 'center', marginTop: 'var(--space-5)', color: 'var(--color-text-muted)' }}>
            Loading packages...
          </p>
        )}

        <div style={{ marginTop: 'var(--space-5)', display: 'flex', gap: 'var(--space-3)', flexWrap: 'wrap' }}>
          <Button disabled={!selected} href={selected ? `/payments?package=${selected}` : undefined}>
            {selected ? 'Continue to payment' : 'Select a plan first'}
          </Button>
          <Button variant="ghost" href="/subscription">
            Back to subscription
          </Button>
        </div>
      </div>
    </main>
  );
}

