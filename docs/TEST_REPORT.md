# Test report

Executed locally on Python 3.14.0 / Windows from `merchant_protection`:

```text
python -m pytest --cov=app --cov-report=term-missing -q
19 passed, 1 warning in 3.25s
TOTAL coverage: 88% (824 statements, 101 missed)
python -m pytest -q
19 passed, 1 warning in 2.45s
```

The only warning is a dependency compatibility/deprecation warning emitted by the installed AnyIO pytest plugin (`CallSpec2` renamed to `CallSpec`). It does not fail tests. Coverage is not a production-readiness guarantee.

| Executed automated test | Expected result | Actual |
|---|---|---|
| `test_registration_duplicate_profile_patch` | Valid registration/profile update succeeds; conflicting email rejected | PASS |
| `test_invalid_profile_fields_rejected` | Invalid email/phone/demo UPI syntax rejected | PASS |
| `test_create_order_rejects_negative_amount_and_generates_qr` | Negative paise rejected; 50000 paise order is PENDING; QR response is PNG | PASS |
| `test_expiry_and_cancelled_order_cannot_be_cancelled_again` | Cancellation prevents repeat cancel and QR use | PASS |
| `test_other_merchant_cannot_read_or_export_order` | Other merchant order hidden; export contains only its own header | PASS |
| `test_success_verification_is_paid_and_idempotent` | Trusted successful matching record verifies; repeat returns same verification and counts once | PASS |
| `test_mismatch_pending_failed_and_missing_results` | Amount, receiver, pending, failed, and not-found cases are distinguished; order stays unpaid | PASS |
| `test_previously_used_reference_is_rejected` | Reference used on a different order returns `DUPLICATE_REFERENCE` | PASS |
| `test_reference_attached_to_a_different_unverified_order_is_mismatch` | Reference bound to a different order returns `ORDER_MISMATCH` | PASS |
| `test_missing_record_simulation_and_untrusted_claim_cannot_pay_order` | Customer-only claim without trusted record returns `NOT_FOUND` | PASS |
| `test_high_risk_is_separate_from_verified_payment` | HIGH risk generates warning while the matching credited payment stays VERIFIED/PAID | PASS |
| `test_verification_repeats_are_safe_across_concurrent_requests` | Four concurrent requests return one verification ID and one paid count | PASS |
| `test_dashboard_filters_csv_reports_and_alert_read` | Dashboard history filter, CSV, read alert and report APIs work | PASS |
| `test_verification_service_failure_fails_closed` | Unavailable adapter returns `VERIFICATION_UNAVAILABLE`; order remains unpaid | PASS |
| `test_intelligence_failure_is_preserved_for_retry` | Failed event remains persisted and can be retried successfully | PASS |
| `test_late_payment_for_expired_order_is_recorded_for_review` | Late expired payment yields `ORDER_EXPIRED`; cancelled payment is `REVIEW_REQUIRED`; neither order is paid | PASS |
| `test_database_records_persist_across_api_requests` | Existing profile/order remain available to subsequent API requests | PASS |
| `test_success_payment_filter_and_csv_formula_protection` | SUCCESS filter works and spreadsheet formula-like reference is escaped in CSV | PASS |
| `test_database_file_persists_across_engine_reopen` | SQLite data remains readable after closing and reopening a new engine | PASS |

Also executed `python -m compileall -q app scripts tests` successfully. A live local Uvicorn smoke test returned HTTP 200 for `/health`, `/docs`, and `/merchant`, and the OpenAPI document exposed 17 paths; the server was stopped cleanly. The deterministic seed command was run twice: both runs reported 3 merchants and 25 orders; database counts remained 3 merchants, 25 orders, 19 simulated payment records, and 25 verification records (plus 17 alerts and 10 intelligence events). The generated seed database was removed after validation.

