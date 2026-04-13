# NL2SQL Assignment Results

## Test Environment
- Date: 2026-04-13
- Runtime: Windows + Python venv (`C:\Users\VEDANT\Desktop\nl2sql\venv`)
- API: FastAPI local (`http://127.0.0.1:8000`)
- LLM: Gemini (`gemini-2.5-flash`)
- DB: SQLite (`clinic.db`)

## Summary
- Total questions: 20
- Passed: 5 (so far)
- Failed: 3 (so far)
- Accuracy: 5 / 8 tested (in progress)
- Incomplete coverage reason: On April 13, 2026, remaining test runs were blocked by Gemini free-tier quota exhaustion (`429 RESOURCE_EXHAUSTED`). This is an external provider limit, not a local API/database crash.

## Detailed Results

| # | Question | Generated SQL | Correct (Y/N) | Result Summary |
|---|---|---|---|---|
| 1 | How many patients do we have? | `SELECT COUNT(id) FROM patients` | Y | Returned `200`, matches seeded data. |
| 2 | List all doctors and their specializations |  |  |  |
| 3 | Show me appointments for last month |  |  |  |
| 4 | Which doctor has the most appointments? |  |  |  |
| 5 | What is the total revenue? |  |  |  |
| 6 | Show revenue by doctor |  |  |  |
| 7 | How many cancelled appointments last quarter? |  |  |  |
| 8 | Top 5 patients by spending |  |  |  |
| 9 | Average treatment cost by specialization |  |  |  |
| 10 | Show monthly appointment count for the past 6 months |  |  |  |
| 11 | Which city has the most patients? |  |  |  |
| 12 | List patients who visited more than 3 times |  |  |  |
| 13 | Show unpaid invoices |  |  |  |
| 14 | What percentage of appointments are no-shows? | `SELECT CAST(SUM(CASE WHEN status = 'no-show' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*) FROM appointments` | N | Uses `no-show` instead of stored `No-Show`, returned `0.0` and undercounts due to status mismatch. |
| 15 | Show the busiest day of the week for appointments | `SELECT CASE STRFTIME('%w', appointment_date) WHEN '0' THEN 'Sunday' WHEN '1' THEN 'Monday' WHEN '2' THEN 'Tuesday' WHEN '3' THEN 'Wednesday' WHEN '4' THEN 'Thursday' WHEN '5' THEN 'Friday' WHEN '6' THEN 'Saturday' END AS day_of_week FROM appointments GROUP BY day_of_week ORDER BY COUNT(id) DESC LIMIT 1` | Y | Correct grouping/order; returned `Monday` as busiest day. |
| 16 | Revenue trend by month | `SELECT STRFTIME('%Y-%m', invoice_date) AS month, SUM(total_amount) AS total_revenue FROM invoices GROUP BY month ORDER BY month` | Y | Correct monthly revenue aggregation; returned 13-month time series. |
| 17 | Average appointment duration by doctor | `SELECT T2.name, AVG(T1.duration_minutes) FROM treatments AS T1 INNER JOIN appointments AS T3 ON T1.appointment_id = T3.id INNER JOIN doctors AS T2 ON T3.doctor_id = T2.id GROUP BY T2.name` | Y | Correct join and average by doctor; returned 15 doctors with durations. |
| 18 | List patients with overdue invoices | `SELECT DISTINCT T1.first_name, T1.last_name FROM patients AS T1 INNER JOIN invoices AS T2 ON T1.id = T2.patient_id WHERE T2.status = 'unpaid'` | N | SQL uses invalid status value (`unpaid`) for this DB (`Paid/Pending/Overdue`), so returned no rows. |
| 19 | Compare revenue between departments | `SELECT d.department, SUM(t.cost) AS total_revenue FROM doctors AS d JOIN appointments AS a ON d.id = a.doctor_id JOIN treatments AS t ON a.id = t.appointment_id GROUP BY d.department ORDER BY total_revenue DESC` | N | Returns treatment-cost totals, not invoice revenue; semantically different from requested department revenue. |
| 20 | Show patient registration trend by month | `SELECT strftime('%Y-%m', registered_date) AS registration_month, COUNT(id) AS patient_count FROM patients GROUP BY registration_month ORDER BY registration_month` | Y | Correct monthly registration trend; returned 19 months of counts. |

## Failed Cases and Why

### Q14: What percentage of appointments are no-shows?
- Failure type: Enum/case mismatch.
- Generated filter value: `status = 'no-show'`
- Stored value in dataset: `No-Show`
- Impact: Incorrectly returned `0.0`.

### Q18: List patients with overdue invoices
- Failure type: Semantic SQL mismatch.
- Generated filter value: `status = 'unpaid'`
- Expected filter value for this schema: `status = 'Overdue'` (or `IN ('Pending', 'Overdue')` for unpaid interpretation).
- Impact: Returned empty result despite overdue records existing.

### Q19: Compare revenue between departments
- Failure type: Metric mismatch.
- Generated metric: `SUM(t.cost)` from treatments.
- Expected intent: invoice-based revenue (for example `SUM(i.total_amount)`) grouped by department.
- Impact: Query runs but measures a different business metric.

## Improvements Planned
- Add stronger prompt constraints for allowed categorical values in `invoices.status`.
- Add a post-generation SQL sanity check for known enum values.
- Retry once with corrective prompt when SQL returns suspiciously empty results.
