# State Rendering

The UI renders states; it never invents them (R6.6).

- Subscription: active (success), grace (warning), suspended (danger), ended (neutral), active_but_unservable (warning), pending_activation (info).
- Enforcement: current (no banner), provisioning_blocked (warning, persistent, Pay now), suspended (danger, persistent, Pay now).
- Payment: pending, verification_pending, verified, failed, timed_out, under_reconciliation each with a fixed icon, message, and colour.
- Colour is never the only signal: icon + text + colour (R6.5).
- Dynamic changes are announced with `aria-live` (R6.4, R10.6).
