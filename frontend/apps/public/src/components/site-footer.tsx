/**
 * SiteFooter — public site chrome.
 * Specification: frontend.txt R8.6 (verbatim tax identity), R10.1.
 */

export function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="container">
        <div className="site-footer__grid">
          <div className="site-footer__brand">
            <h3>NOU Digital Systems</h3>
            <p>
              The billing platform for Kenyan hotspot ISPs. Packages, M-Pesa
              collections, provisioning and subscriber self-service in one
              system.
            </p>
          </div>

          <div>
            <h4>Platform</h4>
            <ul>
              <li>
                <a href="/#platform">How it works</a>
              </li>
              <li>
                <a href="/#packages">Packages</a>
              </li>
              <li>
                <a href="/#coverage">Coverage</a>
              </li>
              <li>
                <a href="/signup">Create an ISP account</a>
              </li>
            </ul>
          </div>

          <div>
            <h4>Account</h4>
            <ul>
              <li>
                <a href="/login">Staff log in</a>
              </li>
              <li>
                <a href="/reset-password">Reset password</a>
              </li>
              <li>
                <a href="/#support">Support</a>
              </li>
              <li>
                <a href="/#status">Service status</a>
              </li>
            </ul>
          </div>

          <div>
            <h4>Company</h4>
            <ul>
              <li>NOU Digital Systems</li>
              <li>Nairobi, Kenya</li>
              <li>
                <a href="tel:+254700000000">+254 700 000 000</a>
              </li>
              <li>
                <a href="mailto:support@nou.ke">support@nou.ke</a>
              </li>
            </ul>
          </div>
        </div>

        <div className="site-footer__bottom">
          <p>
            © 2026 NOU Digital Systems. Prices in Kenya Shillings. Tax note:
            printed verbatim from the tenant record.
          </p>
          <div className="site-footer__legal">
            <a href="/privacy">Privacy</a>
            <a href="/privacy#data">Data protection</a>
            <a href="/#support">Contact</a>
          </div>
        </div>
      </div>
    </footer>
  );
}
