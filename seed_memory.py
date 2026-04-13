from __future__ import annotations

import json
from pathlib import Path


SEED_EXAMPLES: list[tuple[str, str]] = [
    ("How many patients do we have?", "SELECT COUNT(*) AS total_patients FROM patients"),
    ("List all doctors and their specializations", "SELECT name, specialization FROM doctors ORDER BY name"),
    ("Show me appointments for last month", "SELECT a.id, a.appointment_date, a.status, p.first_name, p.last_name, d.name AS doctor_name FROM appointments a JOIN patients p ON p.id = a.patient_id JOIN doctors d ON d.id = a.doctor_id WHERE date(a.appointment_date) >= date('now', 'start of month', '-1 month') AND date(a.appointment_date) < date('now', 'start of month') ORDER BY a.appointment_date DESC"),
    ("Which doctor has the most appointments?", "SELECT d.name, COUNT(*) AS appointment_count FROM appointments a JOIN doctors d ON d.id = a.doctor_id GROUP BY d.name ORDER BY appointment_count DESC LIMIT 1"),
    ("What is the total revenue?", "SELECT SUM(total_amount) AS total_revenue FROM invoices"),
    ("Show revenue by doctor", "SELECT d.name, SUM(i.total_amount) AS total_revenue FROM invoices i JOIN appointments a ON a.patient_id = i.patient_id JOIN doctors d ON d.id = a.doctor_id GROUP BY d.name ORDER BY total_revenue DESC"),
    ("How many cancelled appointments last quarter?", "SELECT COUNT(*) AS cancelled_appointments FROM appointments WHERE status = 'Cancelled' AND date(appointment_date) >= date('now', 'start of month', '-3 months') AND date(appointment_date) < date('now', 'start of month')"),
    ("Top 5 patients by spending", "SELECT p.id, p.first_name, p.last_name, SUM(i.total_amount) AS total_spending FROM invoices i JOIN patients p ON p.id = i.patient_id GROUP BY p.id, p.first_name, p.last_name ORDER BY total_spending DESC LIMIT 5"),
    ("Average treatment cost by specialization", "SELECT d.specialization, AVG(t.cost) AS average_treatment_cost FROM treatments t JOIN appointments a ON a.id = t.appointment_id JOIN doctors d ON d.id = a.doctor_id GROUP BY d.specialization ORDER BY average_treatment_cost DESC"),
    ("Show monthly appointment count for the past 6 months", "SELECT strftime('%Y-%m', appointment_date) AS month, COUNT(*) AS appointment_count FROM appointments WHERE date(appointment_date) >= date('now', '-6 months') GROUP BY strftime('%Y-%m', appointment_date) ORDER BY month"),
    ("Which city has the most patients?", "SELECT city, COUNT(*) AS patient_count FROM patients GROUP BY city ORDER BY patient_count DESC LIMIT 1"),
    ("List patients who visited more than 3 times", "SELECT p.id, p.first_name, p.last_name, COUNT(*) AS visit_count FROM appointments a JOIN patients p ON p.id = a.patient_id GROUP BY p.id, p.first_name, p.last_name HAVING COUNT(*) > 3 ORDER BY visit_count DESC"),
    ("Show unpaid invoices", "SELECT id, patient_id, invoice_date, total_amount, paid_amount, status FROM invoices WHERE status IN ('Pending', 'Overdue') ORDER BY invoice_date DESC"),
    ("What percentage of appointments are no-shows?", "SELECT ROUND(100.0 * SUM(CASE WHEN status = 'No-Show' THEN 1 ELSE 0 END) / COUNT(*), 2) AS no_show_percentage FROM appointments"),
    ("Show the busiest day of the week for appointments", "SELECT strftime('%w', appointment_date) AS weekday_number, COUNT(*) AS appointment_count FROM appointments GROUP BY strftime('%w', appointment_date) ORDER BY appointment_count DESC LIMIT 1"),
    ("Revenue trend by month", "SELECT strftime('%Y-%m', invoice_date) AS month, SUM(total_amount) AS revenue FROM invoices GROUP BY strftime('%Y-%m', invoice_date) ORDER BY month"),
    ("Average appointment duration by doctor", "SELECT d.name, AVG(t.duration_minutes) AS average_duration_minutes FROM treatments t JOIN appointments a ON a.id = t.appointment_id JOIN doctors d ON d.id = a.doctor_id GROUP BY d.name ORDER BY average_duration_minutes DESC"),
    ("List patients with overdue invoices", "SELECT p.id, p.first_name, p.last_name, i.invoice_date, i.total_amount, i.paid_amount FROM invoices i JOIN patients p ON p.id = i.patient_id WHERE i.status = 'Overdue' ORDER BY i.invoice_date DESC"),
    ("Compare revenue between departments", "SELECT d.department, SUM(i.total_amount) AS department_revenue FROM invoices i JOIN appointments a ON a.patient_id = i.patient_id JOIN doctors d ON d.id = a.doctor_id GROUP BY d.department ORDER BY department_revenue DESC"),
    ("Show patient registration trend by month", "SELECT strftime('%Y-%m', registered_date) AS month, COUNT(*) AS registrations FROM patients GROUP BY strftime('%Y-%m', registered_date) ORDER BY month"),
]


BASE_DIR = Path(__file__).resolve().parent
MEMORY_SEED_FILE = BASE_DIR / "memory_seed_data.json"


def seed_memory() -> int:
    payload = [{"question": q, "sql": s} for q, s in SEED_EXAMPLES]
    MEMORY_SEED_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return len(payload)


def main() -> None:
    count = seed_memory()
    print(
        f"Seeded {count} question-SQL examples into {MEMORY_SEED_FILE.name}. "
        "The API loads this data into DemoAgentMemory at runtime."
    )


if __name__ == "__main__":
    main()
