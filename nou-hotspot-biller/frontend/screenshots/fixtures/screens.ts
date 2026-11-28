/**
 * The D02 capture manifest.
 *
 * 91 routed screens + 44 named states = 135 entries.
 * Each entry is captured in 2 themes × 2 breakpoints = 540 images.
 *
 * Dynamic segments use seeded demo identifiers so every run is identical.
 */

export type AppKey = "public" | "captive" | "customer" | "isp-admin" | "superadmin";
export type ScreenKind = "route" | "state";

export interface Screen {
  id: string;
  app: AppKey;
  path: string;
  name: string;
  kind: ScreenKind;
  /** The D02 route a named state renders within. */
  host?: string;
}

export const APPS: Record<AppKey, { port: number; label: string }> = {
  public: { port: 3005, label: "Public / auth" },
  captive: { port: 3001, label: "Captive portal" },
  customer: { port: 3002, label: "Customer portal" },
  "isp-admin": { port: 3003, label: "ISP admin" },
  superadmin: { port: 3004, label: "Superadmin" },
};

export const THEMES = ["light", "dark"] as const;
export type Theme = (typeof THEMES)[number];

export const BREAKPOINTS = {
  desktop: { width: 1440, height: 900 },
  mobile: { width: 390, height: 844 },
} as const;
export type Breakpoint = keyof typeof BREAKPOINTS;

export const TENANT = "safarinet";

/* ------------------------------------------------------------------ */
/* 91 routed screens                                                   */
/* ------------------------------------------------------------------ */

export const ROUTES: Screen[] = [
  // Public / auth — 7
  { id: "P1", app: "public", path: "/", name: "Landing", kind: "route" },
  { id: "P2", app: "public", path: "/signup", name: "Signup", kind: "route" },
  { id: "P3", app: "public", path: "/verify/demo-token", name: "Verify email", kind: "route" },
  { id: "P4", app: "public", path: "/enroll/error", name: "Enrollment error", kind: "route" },
  { id: "P5", app: "public", path: "/reset-password", name: "Reset password", kind: "route" },
  { id: "P6", app: "public", path: "/login", name: "Public login", kind: "route" },
  { id: "P7", app: "public", path: "/privacy", name: "Privacy", kind: "route" },

  // Captive portal — 6
  { id: "C1", app: "captive", path: "/", name: "Phone entry", kind: "route" },
  { id: "C2", app: "captive", path: "/plans", name: "Plan picker", kind: "route" },
  { id: "C3", app: "captive", path: "/checkout/pkg-home-basic", name: "Checkout", kind: "route" },
  { id: "C4", app: "captive", path: "/pay/txn-demo-0001", name: "Payment pending", kind: "route" },
  { id: "C6", app: "captive", path: "/connected/sub-demo-0001", name: "Connected", kind: "route" },
  { id: "C7", app: "captive", path: "/redeem", name: "Voucher redemption", kind: "route" },

  // Customer portal — 16
  { id: "CP1", app: "customer", path: "/auth/otp", name: "OTP sign-in", kind: "route" },
  { id: "CP1b", app: "customer", path: "/auth/recovery", name: "Account recovery", kind: "route" },
  { id: "CP2", app: "customer", path: "/dashboard", name: "Dashboard", kind: "route" },
  { id: "CP3", app: "customer", path: "/subscription", name: "Subscription", kind: "route" },
  { id: "CP4", app: "customer", path: "/renew", name: "Renew", kind: "route" },
  { id: "CP5", app: "customer", path: "/payments", name: "Payment history", kind: "route" },
  { id: "CP6", app: "customer", path: "/payment-methods", name: "Payment methods", kind: "route" },
  { id: "CP7", app: "customer", path: "/devices", name: "Devices", kind: "route" },
  { id: "CP8", app: "customer", path: "/notifications", name: "Notifications", kind: "route" },
  { id: "CP9", app: "customer", path: "/profile", name: "Profile", kind: "route" },
  { id: "CP10", app: "customer", path: "/profile/phone-change", name: "Change phone", kind: "route" },
  { id: "CP11", app: "customer", path: "/support", name: "Support", kind: "route" },
  { id: "CP12", app: "customer", path: "/cancel", name: "Cancel subscription", kind: "route" },
  { id: "CP13", app: "customer", path: "/terms", name: "Terms", kind: "route" },
  { id: "CP14", app: "customer", path: "/payments/pay-demo-0001", name: "Receipt", kind: "route" },
  { id: "CP16", app: "customer", path: "/", name: "Portal entry", kind: "route" },

  // ISP admin — 38
  { id: "I1", app: "isp-admin", path: "/dashboard", name: "Dashboard", kind: "route" },
  { id: "I2", app: "isp-admin", path: "/onboarding", name: "Onboarding checklist", kind: "route" },
  { id: "I3", app: "isp-admin", path: "/subscribers", name: "Subscribers", kind: "route" },
  { id: "I4", app: "isp-admin", path: "/subscribers/sub-demo-0001", name: "Subscriber detail", kind: "route" },
  { id: "I5", app: "isp-admin", path: "/subscribers/sub-demo-0001/sessions", name: "Subscriber sessions", kind: "route" },
  { id: "I6", app: "isp-admin", path: "/subscribers/at-risk", name: "At-risk queue", kind: "route" },
  { id: "I7", app: "isp-admin", path: "/packages", name: "Packages", kind: "route" },
  { id: "I8", app: "isp-admin", path: "/packages/pkg-home-basic/edit", name: "Edit package", kind: "route" },
  { id: "I9", app: "isp-admin", path: "/routers", name: "Routers", kind: "route" },
  { id: "I10", app: "isp-admin", path: "/routers/add", name: "Add router", kind: "route" },
  { id: "I11", app: "isp-admin", path: "/routers/router-demo-0001", name: "Router detail", kind: "route" },
  { id: "I12", app: "isp-admin", path: "/routers/router-demo-0001/sessions", name: "Router sessions", kind: "route" },
  { id: "I13", app: "isp-admin", path: "/zones", name: "Zones and sites", kind: "route" },
  { id: "I14", app: "isp-admin", path: "/transactions", name: "Transactions", kind: "route" },
  { id: "I15", app: "isp-admin", path: "/transactions/pay-demo-0001", name: "Transaction detail", kind: "route" },
  { id: "I16", app: "isp-admin", path: "/vouchers", name: "Vouchers", kind: "route" },
  { id: "I17", app: "isp-admin", path: "/vouchers/generate", name: "Generate vouchers", kind: "route" },
  { id: "I18", app: "isp-admin", path: "/vouchers/batch-demo-0001", name: "Voucher batch", kind: "route" },
  { id: "I19", app: "isp-admin", path: "/refunds", name: "Refunds", kind: "route" },
  { id: "I20", app: "isp-admin", path: "/reports/revenue", name: "Revenue report", kind: "route" },
  { id: "I21", app: "isp-admin", path: "/reports/usage", name: "Usage report", kind: "route" },
  { id: "I22", app: "isp-admin", path: "/reports/routers", name: "Router report", kind: "route" },
  { id: "I23", app: "isp-admin", path: "/reports/scheduled", name: "Scheduled reports", kind: "route" },
  { id: "I24", app: "isp-admin", path: "/reports/custom", name: "Custom report", kind: "route" },
  { id: "I25", app: "isp-admin", path: "/notifications/campaigns", name: "Campaigns", kind: "route" },
  { id: "I26", app: "isp-admin", path: "/notifications/templates", name: "Templates", kind: "route" },
  { id: "I27", app: "isp-admin", path: "/notifications/settings", name: "Notification settings", kind: "route" },
  { id: "I29", app: "isp-admin", path: "/staff", name: "Staff", kind: "route" },
  { id: "I30", app: "isp-admin", path: "/staff/invite", name: "Invite staff", kind: "route" },
  { id: "I31", app: "isp-admin", path: "/staff/audit", name: "Staff audit", kind: "route" },
  { id: "I32", app: "isp-admin", path: "/settings/general", name: "General settings", kind: "route" },
  { id: "I34", app: "isp-admin", path: "/settings/payments", name: "Payment settings", kind: "route" },
  { id: "I35", app: "isp-admin", path: "/settings/refunds", name: "Refund policy", kind: "route" },
  { id: "I36", app: "isp-admin", path: "/settings/tax", name: "Tax settings", kind: "route" },
  { id: "I37", app: "isp-admin", path: "/settings/api-keys", name: "API keys", kind: "route" },
  { id: "I38", app: "isp-admin", path: "/billing/invoices", name: "Platform invoices", kind: "route" },
  { id: "I39", app: "isp-admin", path: "/login", name: "ISP login", kind: "route" },
  { id: "I40", app: "isp-admin", path: "/mfa", name: "ISP MFA", kind: "route" },

  // Superadmin — 24
  { id: "S1", app: "superadmin", path: "/dashboard", name: "Dashboard", kind: "route" },
  { id: "S2", app: "superadmin", path: "/tenants", name: "Tenants", kind: "route" },
  { id: "S3", app: "superadmin", path: "/tenants/tenant-demo-0001", name: "Tenant detail", kind: "route" },
  { id: "S4", app: "superadmin", path: "/tenants/onboard", name: "Onboard tenant", kind: "route" },
  { id: "S5", app: "superadmin", path: "/plans", name: "Plans", kind: "route" },
  { id: "S6", app: "superadmin", path: "/plans/plan-growth/versions/1/edit", name: "Plan version", kind: "route" },
  { id: "S7", app: "superadmin", path: "/invoices", name: "Invoices", kind: "route" },
  { id: "S8", app: "superadmin", path: "/invoices/inv-demo-0001", name: "Invoice detail", kind: "route" },
  { id: "S9", app: "superadmin", path: "/revenue", name: "Revenue", kind: "route" },
  { id: "S10", app: "superadmin", path: "/adjustments", name: "Adjustments", kind: "route" },
  { id: "S11", app: "superadmin", path: "/enforcement", name: "Enforcement", kind: "route" },
  { id: "S12", app: "superadmin", path: "/audit", name: "Audit trail", kind: "route" },
  { id: "S13", app: "superadmin", path: "/feature-flags", name: "Feature flags", kind: "route" },
  { id: "S14", app: "superadmin", path: "/enrollment-tokens", name: "Enrollment tokens", kind: "route" },
  { id: "S15", app: "superadmin", path: "/filing/periods", name: "Filing periods", kind: "route" },
  { id: "S16", app: "superadmin", path: "/filing/periods/2026-10", name: "Period detail", kind: "route" },
  { id: "S17", app: "superadmin", path: "/settings/global", name: "Global settings", kind: "route" },
  { id: "S18", app: "superadmin", path: "/infrastructure/agents", name: "Agents", kind: "route" },
  { id: "S19", app: "superadmin", path: "/infrastructure/payments", name: "Payment infrastructure", kind: "route" },
  { id: "S20", app: "superadmin", path: "/infrastructure/radius", name: "RADIUS", kind: "route" },
  { id: "S21", app: "superadmin", path: "/infrastructure/routers", name: "Router infrastructure", kind: "route" },
  { id: "S22", app: "superadmin", path: "/infrastructure/sms", name: "SMS infrastructure", kind: "route" },
  { id: "S23", app: "superadmin", path: "/login", name: "Superadmin login", kind: "route" },
  { id: "S24", app: "superadmin", path: "/mfa", name: "Superadmin MFA", kind: "route" },
];

/* ------------------------------------------------------------------ */
/* 44 named states                                                     */
/* ------------------------------------------------------------------ */

export const STATES: Screen[] = [
  { id: "C5", app: "captive", path: "/pay/txn-demo-0001", host: "C4", name: "Payment failed", kind: "state" },
  { id: "C8", app: "captive", path: "/connected/sub-demo-0001", host: "C6", name: "Session status on revisit", kind: "state" },
  { id: "C14", app: "captive", path: "/", host: "C1", name: "Service unavailable", kind: "state" },

  { id: "CP2a", app: "customer", path: "/dashboard", host: "CP2", name: "Grace banner", kind: "state" },
  { id: "CP2b", app: "customer", path: "/dashboard", host: "CP2", name: "Suspended banner", kind: "state" },
  { id: "CP4a", app: "customer", path: "/renew", host: "CP4", name: "Payment failed", kind: "state" },
  { id: "CP4b", app: "customer", path: "/renew", host: "CP4", name: "Payment pending", kind: "state" },
  { id: "CP5a", app: "customer", path: "/payments", host: "CP5", name: "Empty history", kind: "state" },
  { id: "CP5b", app: "customer", path: "/payments", host: "CP5", name: "Payment failed row", kind: "state" },
  { id: "CP5c", app: "customer", path: "/payments", host: "CP5", name: "Refunded row", kind: "state" },
  { id: "CP6a", app: "customer", path: "/subscription", host: "CP3", name: "Ended subscription", kind: "state" },
  { id: "CP8a", app: "customer", path: "/payment-methods", host: "CP6", name: "No method saved", kind: "state" },
  { id: "CP8c", app: "customer", path: "/payment-methods", host: "CP6", name: "Method verification failed", kind: "state" },
  { id: "CP10a", app: "customer", path: "/devices", host: "CP7", name: "Device limit reached", kind: "state" },
  { id: "CP11a", app: "customer", path: "/notifications", host: "CP8", name: "All notifications read", kind: "state" },
  { id: "CP16a", app: "customer", path: "/payments/pay-demo-0001", host: "CP14", name: "Receipt not found", kind: "state" },

  { id: "I1a", app: "isp-admin", path: "/dashboard", host: "I1", name: "Empty dashboard, first login", kind: "state" },
  { id: "I1b", app: "isp-admin", path: "/dashboard", host: "I1", name: "Enforcement banner", kind: "state" },
  { id: "I3a", app: "isp-admin", path: "/subscribers", host: "I3", name: "No subscribers", kind: "state" },
  { id: "I4a", app: "isp-admin", path: "/subscribers/sub-demo-0001", host: "I4", name: "Suspended subscriber", kind: "state" },
  { id: "I4b", app: "isp-admin", path: "/subscribers/sub-demo-0001", host: "I4", name: "No payment history", kind: "state" },
  { id: "I5a", app: "isp-admin", path: "/subscribers/sub-demo-0001/sessions", host: "I5", name: "No sessions", kind: "state" },
  { id: "I9a", app: "isp-admin", path: "/routers", host: "I9", name: "No routers", kind: "state" },
  { id: "I10a", app: "isp-admin", path: "/packages/pkg-home-basic/edit", host: "I8", name: "Version locked", kind: "state" },
  { id: "I15a", app: "isp-admin", path: "/transactions/pay-demo-0001", host: "I15", name: "Refund in progress", kind: "state" },
  { id: "I16a", app: "isp-admin", path: "/vouchers", host: "I16", name: "No vouchers", kind: "state" },
  { id: "I16b", app: "isp-admin", path: "/vouchers", host: "I16", name: "Expired batch", kind: "state" },
  { id: "I19a", app: "isp-admin", path: "/refunds", host: "I19", name: "Refund rejected", kind: "state" },
  { id: "I20a", app: "isp-admin", path: "/reports/revenue", host: "I20", name: "No revenue yet", kind: "state" },
  { id: "I22a", app: "isp-admin", path: "/reports/routers", host: "I22", name: "Router offline", kind: "state" },
  { id: "I31a", app: "isp-admin", path: "/staff/audit", host: "I31", name: "Empty audit trail", kind: "state" },
  { id: "I39a", app: "isp-admin", path: "/settings/api-keys", host: "I37", name: "Key revoked", kind: "state" },
  { id: "I41a", app: "isp-admin", path: "/staff", host: "I29", name: "Only owner remains", kind: "state" },
  { id: "I43a", app: "isp-admin", path: "/settings/general", host: "I32", name: "Settings save failed", kind: "state" },

  { id: "S1a", app: "superadmin", path: "/dashboard", host: "S1", name: "Alert mode", kind: "state" },
  { id: "S2a", app: "superadmin", path: "/tenants", host: "S2", name: "No tenants", kind: "state" },
  { id: "S3a", app: "superadmin", path: "/tenants/tenant-demo-0001", host: "S3", name: "Tenant suspended", kind: "state" },
  { id: "S3b", app: "superadmin", path: "/tenants/tenant-demo-0001", host: "S3", name: "Tenant pending verification", kind: "state" },
  { id: "S8a", app: "superadmin", path: "/invoices/inv-demo-0001", host: "S8", name: "Dispute open", kind: "state" },
  { id: "S9a", app: "superadmin", path: "/revenue", host: "S9", name: "No revenue data", kind: "state" },
  { id: "S11a", app: "superadmin", path: "/settings/global", host: "S17", name: "Settings conflict", kind: "state" },
  { id: "S19a", app: "superadmin", path: "/infrastructure/payments", host: "S19", name: "Provider degraded", kind: "state" },
  { id: "S20a", app: "superadmin", path: "/enforcement", host: "S11", name: "Enforcement blocked", kind: "state" },
  { id: "S25a", app: "superadmin", path: "/enrollment-tokens", host: "S14", name: "Token expired", kind: "state" },
];

export const ALL_SCREENS: Screen[] = [...ROUTES, ...STATES];

export const EXPECTED_IMAGES =
  ALL_SCREENS.length * THEMES.length * Object.keys(BREAKPOINTS).length;

export function urlFor(screen: Screen): string {
  const port = APPS[screen.app].port;
  const separator = screen.path.includes("?") ? "&" : "?";
  const params = [`tenant=${TENANT}`, `theme={theme}`];
  if (screen.kind === "state") params.push(`state=${screen.id}`);
  return `http://localhost:${port}${screen.path}${separator}${params.join("&")}`;
}

export function fileNameFor(screen: Screen, theme: Theme, breakpoint: Breakpoint): string {
  return `${screen.app}--${screen.id}--${breakpoint}--${theme}.png`;
}
