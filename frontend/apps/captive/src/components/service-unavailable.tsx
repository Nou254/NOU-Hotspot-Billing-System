/** ServiceUnavailable — captive-portal component.
 *  Renders the C14 state: a dismissible, persistent banner shown when the
 *  tenant is suspended or no router is online. Exposes the reason and a
 *  support contact so the page never hides the outage from the subscriber.
 */ export function ServiceUnavailable({
  message = 'Service is currently unavailable',
  detail = 'This network’s service is off. Please contact your ISP for assistance.',
  cta = 'Contact support',
  href = 'mailto:support@nouhb.ke',
}: {
  message?: string;
  detail?: string;
  cta?: string;
  href?: string;
}) {
  return (
    <div className="c14">
      <p className="c14__lead">{message}</p>
      <p className="c14__detail">{detail}</p>
      <a className="c14__link" href={href}>
        {cta}
      </a>
    </div>
  );
}
