# Closed Decisions

- **Position A.** The platform owns both themes. Tenants supply a logo and trading name only.
- **Pricing.** Base platform subscription plus per-subscriber overage. Never a percentage of ISP collections.
- **Non-custody.** Subscriber funds settle directly to the ISP's merchant account. N.O.U. holds no subscriber money.
- **Two ledgers.** `subscriber_payments` (Ledger 1) and `platform_fee_entries → platform_invoices → platform_invoice_payments` (Ledger 2), with no foreign key between them.
- **Four state machines.** Tenant enforcement, subscriber lifecycle, payment lifecycle, provisioning lifecycle. Independent clocks.
- **30-day windows.** 30 days of `active_but_unservable` before `ended`; 30 days suspended before `ended`.
- **Billing schedule.** Monthly, after period end: snapshot → fee entries → invoice → issue → enforce Day 31 / Day 60.
- **Aggregator-first payments.** Central Daraja and ISP Daraja are alternatives subject to authorisation.
