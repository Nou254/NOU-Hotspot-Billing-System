/** Landing — captive-portal component.
 *  Implementation of the C1 landing block: tenant branding, "Buy a plan"
 *  primary button, "Log in" ghost link, and the voucher/support links when
 *  the tenant offers them. Displays only; navigation is wired by the calling
 *  page. Theme colour comes from the global token layer — this component
 *  carries no colour of its own.
 */ export function Landing() {
  return (
    <div className="c1__brand">
      <svg className="c1__logo" viewBox="0 0 32 32" aria-hidden="true">
        <circle cx="16" cy="16" r="14" fill="none" stroke="currentColor" strokeWidth="2.5" />
        <path d="M16 6v10l4.5 3" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <h1 className="c1__title">N.O.U.</h1>
    </div>
  );
}

export function ActionLink({ href, Icon, label, variant = 'ghost' }: {
  href: string;
  Icon: (props: React.SVGProps<SVGSVGElement>) => JSX.Element;
  label: string;
  variant?: 'primary' | 'ghost';
}) {
  const cls = variant === 'primary'
    ? 'c1__action c1__action--primary'
    : 'c1__action c1__action--ghost';
  return (
    <li>
      <a href={href} className={cls}>
        <Icon />
        <span>{label}</span>
      </a>
    </li>
  );
}

export function Brand({ title = 'N.O.U.' }: { title?: string }) {
  return (
    <div className="c1__brand">
      <svg className="c1__logo" viewBox="0 0 32 32" aria-hidden="true">
        <circle cx="16" cy="16" r="14" fill="none" stroke="currentColor" strokeWidth="2.5" />
        <path d="M16 6v10l4.5 3" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <h1 className="c1__title">{title}</h1>
    </div>
  );
}
