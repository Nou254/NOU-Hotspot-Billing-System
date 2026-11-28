// Generates the per-table model modules and the per-queue worker modules.
// Both are import surfaces over nou.models.tables / nou.workers.tasks.
const fs = require('fs');
const path = require('path');

const root = path.join(__dirname, '..', 'backend', 'src', 'nou');

const shared = {
  adjustment: ['Adjustment', 'adjustments'],
  audit_log: ['AuditLog', 'audit_log'],
  billing_period: ['BillingPeriod', 'billing_periods'],
  command_policy: ['CommandPolicy', 'command_policies'],
  enrollment_token: ['EnrollmentToken', 'enrollment_tokens'],
  feature_flag: ['FeatureFlag', 'feature_flags'],
  global_setting: ['GlobalSetting', 'global_settings'],
  impersonation: ['ImpersonationSession', 'impersonation_sessions'],
  invoice_dispute: ['InvoiceDispute', 'invoice_disputes'],
  notification_template: ['NotificationTemplate', 'notification_templates'],
  nou_staff: ['NouStaff', 'nou_staff'],
  plan: ['Plan', 'plans'],
  platform_fee_entry: ['PlatformFeeEntry', 'platform_fee_entries'],
  platform_invoice: ['PlatformInvoice', 'platform_invoices'],
  platform_invoice_payment: ['PlatformInvoicePayment', 'platform_invoice_payments'],
  snapshot: ['Snapshot', 'snapshots'],
  tenant: ['Tenant', 'tenants'],
  webhook_delivery: ['WebhookDelivery', 'webhook_deliveries'],
};

const tenant = {
  api_key: ['ApiKey', 'api_keys'],
  campaign: ['Campaign', 'campaigns'],
  campaign_recipient: ['CampaignRecipient', 'campaign_recipients'],
  grace_extension: ['GraceExtension', 'grace_extensions'],
  notification_delivery: ['NotificationDelivery', 'notification_deliveries'],
  notification_preference: ['NotificationPreference', 'notification_preferences'],
  package: ['Package', 'packages'],
  package_version: ['PackageVersion', 'package_versions'],
  payment_channel: ['PaymentChannel', 'payment_channels'],
  payment_mandate: ['PaymentMandate', 'payment_mandates'],
  payment_reconciliation: ['PaymentReconciliation', 'payment_reconciliations'],
  payment_transaction: ['PaymentTransaction', 'payment_transactions'],
  provisioning_command: ['ProvisioningCommand', 'provisioning_commands'],
  reconciliation_discrepancy: ['ReconciliationDiscrepancy', 'reconciliation_discrepancies'],
  refund_request: ['RefundRequest', 'refund_requests'],
  reminder_delivery_log: ['ReminderDeliveryLog', 'reminder_delivery_log'],
  router: ['Router', 'routers'],
  router_health_check: ['RouterHealthCheck', 'router_health_checks'],
  session: ['Session', 'sessions'],
  settlement_report: ['SettlementReport', 'settlement_reports'],
  site: ['Site', 'sites'],
  sms_budget: ['SmsBudget', 'sms_budgets'],
  sms_usage: ['SmsUsage', 'sms_usage'],
  staff_notification_preference: ['StaffNotificationPreference', 'staff_notification_preferences'],
  state_transition: ['StateTransition', 'state_transitions'],
  subscriber: ['Subscriber', 'subscribers'],
  subscriber_device: ['SubscriberDevice', 'subscriber_devices'],
  subscription: ['Subscription', 'subscriptions'],
  tenant_setting: ['TenantSetting', 'tenant_settings'],
  user: ['User', 'users'],
  voucher: ['Voucher', 'vouchers'],
  voucher_batch: ['VoucherBatch', 'voucher_batches'],
  zone: ['Zone', 'zones'],
};

function write(rel, body) {
  const file = path.join(root, rel);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, body, 'utf8');
}

for (const [mod, [cls, table]] of Object.entries(shared)) {
  write(
    path.join('models', 'shared', `${mod}.py`),
    `"""Shared model: \`\`public.${table}\`\`.

The declaration lives in :mod:\`nou.models.tables\`, which owns the single
SQLAlchemy metadata for the platform schema. This module is the per-table import
surface: \`\`from nou.models.shared.${mod} import ${cls}\`\`.

Specification: Chapter 21 §21.2–21.3.
"""

from __future__ import annotations

from nou.models.tables import ${cls}

__all__ = ["${cls}"]
`,
  );
}

for (const [mod, [cls, table]] of Object.entries(tenant)) {
  write(
    path.join('models', 'tenant', `${mod}.py`),
    `"""Tenant model: \`\`${table}\`\` in every tenant schema.

The declaration lives in :mod:\`nou.models.tables\`; the table is created inside
each \`\`tenant_<uuid>\`\` schema by the tenant migration runner. Import it from
here to keep the dependency on the metadata module explicit.

Specification: Chapter 21 §21.2–21.3.
"""

from __future__ import annotations

from nou.models.tables import ${cls}

__all__ = ["${cls}"]
`,
  );
}

const workers = {
  'payments/callback_processor': ['process_callback'],
  'payments/verification': ['verify_pending_payments'],
  'payments/reconciliation': ['reconcile_settlements'],
  'provisioning/dispatcher': ['dispatch_ready_commands'],
  'provisioning/retry_scheduler': ['requeue_due_commands'],
  'provisioning/expiry_scanner': ['expire_stale_commands'],
  'notifications/reminder_scheduler': ['sweep_due_reminders'],
  'billing/snapshot_generator': ['generate_snapshots'],
  'billing/invoice_generator': ['run_monthly_billing', 'evaluate_enforcement'],
  'subscription/timer': ['scan_due_subscriptions'],
  'subscription/dunning': ['run_dunning_retries'],
  'cleanup/retention': ['purge_expired_records'],
};

const queueOf = (mod) => mod.split('/')[0];

for (const [mod, names] of Object.entries(workers)) {
  const imported = names.join(',\n    ');
  write(
    path.join('workers', `${mod}.py`),
    `"""Celery tasks: ${mod.split('/')[1].replace(/_/g, ' ')} (${queueOf(mod)} queue).

Task bodies live in :mod:\`nou.workers.tasks\`, which is the only module that
declares them. This module is the registered path in \`\`celery_app.include\`\` and
in \`\`beat_schedule\`\`, so importing it is what makes the task routable.

Specification: Chapter 3 §3.9, Chapter 21.
"""

from __future__ import annotations

from nou.workers.tasks import (
    ${imported},
)

__all__ = [${names.map((n) => `"${n}"`).join(', ')}]
`,
  );
}

console.log('models', Object.keys(shared).length + Object.keys(tenant).length, 'workers', Object.keys(workers).length);
