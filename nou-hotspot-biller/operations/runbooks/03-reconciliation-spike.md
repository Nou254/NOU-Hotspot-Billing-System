# Reconciliation discrepancy spike

**Severity:** see `operations/alerts/`.
**Owner:** on-call engineer.

## Symptoms
- Describe the alert or report that triggers this runbook.

## Diagnosis
1. Check the dashboards named in `operations/dashboards/operations.json`.
2. Query the audit trails and state transitions for the affected entity.
3. Identify whether the cause is the platform, a provider, or the ISP's network.

## Action
1. Contain the impact (feature flag, queue pause, rollback).
2. Apply the documented recovery step.
3. Verify with the acceptance checks in Chapter 26.

## Escalation and follow-up
Escalate per Chapter 27. Record the incident and any action items.
