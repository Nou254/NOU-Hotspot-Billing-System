/**
 * P3 — Email verification
 * Route: /verify/:token
 * Application: public
 * Specification: docs/screens/screen-inventory.md (D02 register)
 *
 * The token is validated server-side on every request, so this route stays
 * dynamic (no static export). Scaffold placeholder: no business logic.
 */
export default function Page({ params }: { params: { token: string } }) {
  return (
    <main data-screen="P3" id="main-content" className="site-main">
      <h1>P3 — Email verification</h1>
      <p>Token: {params.token}</p>
      <p>Phase 1 implementation pending.</p>
    </main>
  );
}
