'use client';

/**
 * SiteHeader — public site chrome.
 * Specification: frontend.txt R5.5 (keyboard), R5.7 (touch targets),
 * R10.4 (focus management), R2.1 (semantic tokens only).
 *
 * The reference public site's structure: a thin top bar over a sticky
 * header that carries the brand, the primary navigation and the two
 * account actions.
 */

import { useState } from 'react';

const NAV = [
  { href: '/#platform', label: 'Platform' },
  { href: '/#packages', label: 'Packages' },
  { href: '/#coverage', label: 'Coverage' },
  { href: '/#support', label: 'Support' },
];

export function SiteHeader() {
  const [open, setOpen] = useState(false);

  return (
    <>
      <div className="top-bar">
        <div className="container top-bar__inner">
          <div className="top-bar__group">
            <span className="top-bar__brand">NOU Digital Systems</span>
            <span className="top-bar__sep" aria-hidden="true">
              |
            </span>
            <span>Hotspot billing for Kenyan ISPs</span>
          </div>
          <div className="top-bar__group">
            <a href="tel:+254700000000">+254 700 000 000</a>
            <span className="top-bar__sep" aria-hidden="true">
              |
            </span>
            <a href="mailto:support@nou.ke">support@nou.ke</a>
            <span className="top-bar__sep" aria-hidden="true">
              |
            </span>
            <a href="/login">Staff log in</a>
          </div>
        </div>
      </div>

      <header className="site-header">
        <div className="container site-header__inner">
          <a className="brand" href="/">
            <span className="brand__mark" aria-hidden="true">
              NOU
            </span>
            <span className="brand__text">
              <h1>NOU Digital Systems</h1>
              <p>Hotspot Billing Platform</p>
            </span>
          </a>

          <nav
            className="site-nav"
            id="site-nav"
            data-open={open ? 'true' : 'false'}
            aria-label="Primary"
          >
            <ul>
              {NAV.map((item) => (
                <li key={item.href}>
                  <a href={item.href} onClick={() => setOpen(false)}>
                    {item.label}
                  </a>
                </li>
              ))}
            </ul>
          </nav>

          <div className="site-header__actions">
            <a className="btn btn--ghost" href="/login">
              Log in
            </a>
            <a className="btn btn--primary" href="/signup">
              Get started
            </a>
            <button
              type="button"
              className="menu-toggle"
              aria-expanded={open}
              aria-controls="site-nav"
              aria-label={open ? 'Close menu' : 'Open menu'}
              onClick={() => setOpen((value) => !value)}
            >
              <span aria-hidden="true" />
              <span aria-hidden="true" />
              <span aria-hidden="true" />
            </button>
          </div>
        </div>
      </header>
    </>
  );
}
