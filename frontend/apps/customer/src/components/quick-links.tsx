/**
 * quick-links — application-specific component.
 *
 * The portal shortcuts shown under the dashboard summary.
 */

export function QuickLinks({
  links,
}: {
  links: { href: string; label: string }[];
}) {
  return (
    <nav className="cp__actions" aria-label="Account shortcuts">
      {links.map((link) => (
        <a className="cp__link" href={link.href} key={link.href}>
          {link.label}
        </a>
      ))}
    </nav>
  );
}
