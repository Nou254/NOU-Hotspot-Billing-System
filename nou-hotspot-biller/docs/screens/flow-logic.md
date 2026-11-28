# Flow Logic

The five normative flows: public/authentication, captive portal, customer portal, ISP administration, superadmin. Each route's entry points, state-driven routing, guards, and exits are specified in the Phase 0 flow document.

Key rules: the captive portal flow is linear (C1→C2→C3→C4→C6); the customer portal is state-driven at CP2; the ISP admin blocks operational screens under `suspended`; role guards hide navigation but the API enforces.
