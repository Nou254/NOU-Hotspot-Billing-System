/**
 * P6 — Public login
 * Route: /login
 * Application: public
 * Specification: docs/screens/screen-inventory.md (D02 register)
 *
 * Sign-in for existing ISP staff and platform operators, with links to the
 * password reset flow and the self-serve ISP signup.
 */
export default function Page() {
  return (
    <main data-screen="P6" id="main-content" className="site-main">
      <div className="app-shell__content">
        <div className="breadcrumb">
          <a href="/">Home</a>
          <span className="breadcrumb__sep">/</span>
          <span>Log in</span>
        </div>

        <header className="app-shell__content-header">
          <p className="app-shell__kicker">Welcome back</p>
          <h1 className="app-shell__title">Log in</h1>
          <p className="app-shell__desc">
            Sign in to your ISP console or the platform superadmin.
          </p>
        </header>

        <div className="card">
          <form className="app-form" method="post">
            <div className="app-form__group">
              <label className="app-form__label" htmlFor="email">
                Email
              </label>
              <input
                id="email"
                name="email"
                type="email"
                className="app-form__field"
                placeholder="admin@safarinet.co.ke"
                autoComplete="email"
              />
            </div>

            <div className="app-form__group">
              <label className="app-form__label" htmlFor="password">
                Password
              </label>
              <input
                id="password"
                name="password"
                type="password"
                className="app-form__field"
                placeholder="Your password"
                autoComplete="current-password"
              />
            </div>

            <div className="app-form__actions">
              <button type="submit" className="btn btn--primary">
                Log in
              </button>
              <a className="btn btn--ghost" href="/reset-password">
                Forgot password?
              </a>
            </div>
          </form>
        </div>

        <p className="app-shell__desc">
          New to N.O.U.? <a href="/signup">Create an ISP account</a>.
        </p>
      </div>
    </main>
  );
}
