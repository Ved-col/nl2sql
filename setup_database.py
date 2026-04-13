from __future__ import annotations

import random
import sqlite3
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "clinic.db"
SEED = 20260413

SPECIALIZATIONS = [
    "Dermatology",
    "Cardiology",
    "Orthopedics",
    "General",
    "Pediatrics",
]

DEPARTMENTS = {
    "Dermatology": "Dermatology",
    "Cardiology": "Cardiology",
    "Orthopedics": "Orthopedics",
    "General": "General Medicine",
    "Pediatrics": "Pediatrics",
}

CITIES = [
    "New York",
    "Los Angeles",
    "Chicago",
    "Houston",
    "Phoenix",
    "Philadelphia",
    "San Antonio",
    "San Diego",
    "Dallas",
]

MALE_FIRST_NAMES = [
    "Aaron",
    "Aditya",
    "Aiden",
    "Akash",
    "Amit",
    "Arjun",
    "Arman",
    "Benjamin",
    "Daniel",
    "David",
    "Dev",
    "Ethan",
    "Harsh",
    "Ishaan",
    "James",
    "Jason",
    "Kabir",
    "Kunal",
    "Leo",
    "Lucas",
    "Marcus",
    "Michael",
    "Mohit",
    "Nathan",
    "Nikhil",
    "Noah",
    "Oliver",
    "Owen",
    "Pranav",
    "Raj",
    "Rohan",
    "Ryan",
    "Samir",
    "Sanjay",
    "Siddharth",
    "Thomas",
    "Vikram",
    "William",
    "Yash",
    "Zane",
]

FEMALE_FIRST_NAMES = [
    "Aanya",
    "Aditi",
    "Aisha",
    "Amelia",
    "Ananya",
    "Anika",
    "Bella",
    "Chloe",
    "Diana",
    "Emma",
    "Eva",
    "Fatima",
    "Grace",
    "Hannah",
    "Isha",
    "Ivy",
    "Kiara",
    "Lily",
    "Maya",
    "Meera",
    "Mia",
    "Neha",
    "Nora",
    "Olivia",
    "Pooja",
    "Priya",
    "Riya",
    "Sara",
    "Sofia",
    "Sonia",
    "Sophia",
    "Tara",
    "Trisha",
    "Uma",
    "Vanya",
    "Zara",
]

LAST_NAMES = [
    "Agrawal",
    "Bansal",
    "Brown",
    "Chandra",
    "Carter",
    "Desai",
    "Gupta",
    "Hassan",
    "Iyer",
    "Jain",
    "Johnson",
    "Kapoor",
    "Khan",
    "Kumar",
    "Lee",
    "Martin",
    "Mehta",
    "Miller",
    "Nair",
    "Patel",
    "Rao",
    "Rodriguez",
    "Shah",
    "Sharma",
    "Singh",
    "Smith",
    "Taylor",
    "Thomas",
    "Verma",
    "Williams",
    "Wilson",
    "Yadav",
]

TREATMENT_NAMES = [
    "Consultation",
    "Follow-up Review",
    "Blood Test",
    "ECG",
    "X-Ray",
    "MRI Scan",
    "Physiotherapy Session",
    "Skin Biopsy",
    "Vaccination",
    "Wound Dressing",
    "Prescription Review",
    "Ultrasound",
    "Joint Injection",
    "Minor Procedure",
    "Health Checkup",
]


@dataclass(frozen=True)
class Patient:
    id: int
    first_name: str
    last_name: str
    city: str
    gender: str


def random_date_between(rng: random.Random, start: date, end: date) -> date:
    span = (end - start).days
    return start + timedelta(days=rng.randint(0, span))


def random_datetime_between(rng: random.Random, start: datetime, end: datetime) -> datetime:
    span_seconds = int((end - start).total_seconds())
    return start + timedelta(seconds=rng.randint(0, span_seconds))


def maybe_none(rng: random.Random, value: str, probability: float) -> str | None:
    return None if rng.random() < probability else value


def generate_unique_people(
    rng: random.Random,
    first_names: list[str],
    last_names: list[str],
    count: int,
) -> list[tuple[str, str]]:
    combos = [(first, last) for first in first_names for last in last_names]
    rng.shuffle(combos)
    if count > len(combos):
        raise ValueError("Not enough unique name combinations available.")
    return combos[:count]


def build_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            date_of_birth DATE,
            gender TEXT,
            city TEXT,
            registered_date DATE
        );

        CREATE TABLE doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            specialization TEXT,
            department TEXT,
            phone TEXT
        );

        CREATE TABLE appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            doctor_id INTEGER,
            appointment_date DATETIME,
            status TEXT,
            notes TEXT,
            FOREIGN KEY (patient_id) REFERENCES patients(id),
            FOREIGN KEY (doctor_id) REFERENCES doctors(id)
        );

        CREATE TABLE treatments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            appointment_id INTEGER,
            treatment_name TEXT,
            cost REAL,
            duration_minutes INTEGER,
            FOREIGN KEY (appointment_id) REFERENCES appointments(id)
        );

        CREATE TABLE invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            invoice_date DATE,
            total_amount REAL,
            paid_amount REAL,
            status TEXT,
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        );
        """
    )


def seed_doctors(conn: sqlite3.Connection, rng: random.Random) -> list[dict[str, object]]:
    doctor_rows: list[dict[str, object]] = []
    doctor_names = generate_unique_people(
        rng,
        [
            "Aarav",
            "Aditi",
            "Aisha",
            "Amara",
            "Anika",
            "Arjun",
            "Dev",
            "Elena",
            "Isha",
            "Kabir",
            "Maya",
            "Neha",
            "Priya",
            "Rohan",
            "Sara",
            "Sonia",
            "Vikram",
        ],
        [
            "Patel",
            "Shah",
            "Sharma",
            "Singh",
            "Kapoor",
            "Mehta",
            "Gupta",
            "Rao",
            "Nair",
            "Iyer",
            "Khan",
            "Jain",
        ],
        15,
    )

    rows = []
    for idx, (first, last) in enumerate(doctor_names, start=1):
        specialization = SPECIALIZATIONS[(idx - 1) % len(SPECIALIZATIONS)]
        department = DEPARTMENTS[specialization]
        rows.append(
            (
                f"Dr. {first} {last}",
                specialization,
                department,
                f"+1-555-{rng.randint(200, 999)}-{rng.randint(1000, 9999)}",
            )
        )
        doctor_rows.append({"name": f"Dr. {first} {last}", "specialization": specialization})

    conn.executemany(
        """
        INSERT INTO doctors (name, specialization, department, phone)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )
    return doctor_rows


def seed_patients(conn: sqlite3.Connection, rng: random.Random) -> list[Patient]:
    patients: list[Patient] = []
    male_names = generate_unique_people(rng, MALE_FIRST_NAMES, LAST_NAMES, 100)
    female_names = generate_unique_people(rng, FEMALE_FIRST_NAMES, LAST_NAMES, 100)

    rows = []
    today = date.today()
    registered_start = today - timedelta(days=540)
    registered_end = today - timedelta(days=1)

    for patient_id in range(1, 201):
        if patient_id <= 100:
            first_name, last_name = male_names[patient_id - 1]
            gender = "M"
        else:
            first_name, last_name = female_names[patient_id - 101]
            gender = "F"

        city = rng.choice(CITIES)
        registered_date = random_date_between(rng, registered_start, registered_end)
        age_days = rng.randint(18 * 365, 85 * 365)
        dob = today - timedelta(days=age_days)

        email_local = f"{first_name.lower()}.{last_name.lower()}{patient_id}"
        email = maybe_none(rng, f"{email_local}@example.com", 0.14)
        phone = maybe_none(
            rng,
            f"+1-202-{rng.randint(200, 999)}-{rng.randint(1000, 9999)}",
            0.12,
        )

        rows.append(
            (
                first_name,
                last_name,
                email,
                phone,
                dob.isoformat(),
                gender,
                city,
                registered_date.isoformat(),
            )
        )
        patients.append(Patient(patient_id, first_name, last_name, city, gender))

    conn.executemany(
        """
        INSERT INTO patients (
            first_name, last_name, email, phone, date_of_birth, gender, city, registered_date
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    return patients


def build_weighted_ids(items: list[int], heavy: list[int], medium: list[int], *,
                       heavy_weight: int, medium_weight: int, base_weight: int) -> list[int]:
    weighted: list[int] = []
    heavy_set = set(heavy)
    medium_set = set(medium)
    for item in items:
        if item in heavy_set:
            weighted.extend([item] * heavy_weight)
        elif item in medium_set:
            weighted.extend([item] * medium_weight)
        else:
            weighted.extend([item] * base_weight)
    return weighted


def seed_appointments(
    conn: sqlite3.Connection,
    rng: random.Random,
    patient_count: int,
    doctor_count: int,
) -> tuple[list[int], Counter[str], list[int]]:
    today = datetime.now()
    start = today - timedelta(days=365)

    patient_ids = list(range(1, patient_count + 1))
    doctor_ids = list(range(1, doctor_count + 1))

    heavy_patients = patient_ids[:20]
    medium_patients = patient_ids[20:65]
    patient_pool = build_weighted_ids(
        patient_ids,
        heavy_patients,
        medium_patients,
        heavy_weight=8,
        medium_weight=3,
        base_weight=1,
    )

    heavy_doctors = doctor_ids[:3]
    medium_doctors = doctor_ids[3:8]
    doctor_pool = build_weighted_ids(
        doctor_ids,
        heavy_doctors,
        medium_doctors,
        heavy_weight=8,
        medium_weight=3,
        base_weight=1,
    )

    status_weights = [
        ("Completed", 58),
        ("Scheduled", 17),
        ("Cancelled", 15),
        ("No-Show", 10),
    ]
    status_pool = [status for status, weight in status_weights for _ in range(weight)]

    rows = []
    status_counter: Counter[str] = Counter()
    completed_appointment_ids: list[int] = []

    for _ in range(500):
        patient_id = rng.choice(patient_pool)
        doctor_id = rng.choice(doctor_pool)
        appointment_dt = random_datetime_between(rng, start, today)
        status = rng.choice(status_pool)
        notes = None
        if rng.random() >= 0.33:
            note_templates = [
                "Routine checkup",
                "Follow-up for prior visit",
                "Discussed test results",
                "Medication review",
                "New symptoms reported",
                "Annual wellness visit",
                "Post-treatment review",
                "Patient requested evening slot",
            ]
            notes = rng.choice(note_templates)

        rows.append((patient_id, doctor_id, appointment_dt.isoformat(sep=" "), status, notes))
        status_counter[status] += 1

    cursor = conn.executemany(
        """
        INSERT INTO appointments (patient_id, doctor_id, appointment_date, status, notes)
        VALUES (?, ?, ?, ?, ?)
        """,
        rows,
    )

    appointment_ids = list(range(1, 501))
    for appointment_id, row in zip(appointment_ids, rows):
        if row[3] == "Completed":
            completed_appointment_ids.append(appointment_id)

    return appointment_ids, status_counter, completed_appointment_ids


def seed_treatments(
    conn: sqlite3.Connection,
    rng: random.Random,
    completed_appointment_ids: list[int],
) -> Counter[str]:
    rows = []
    treatment_counter: Counter[str] = Counter()

    for _ in range(350):
        appointment_id = rng.choice(completed_appointment_ids)
        treatment_name = rng.choice(TREATMENT_NAMES)
        cost = round(rng.uniform(50, 5000), 2)
        duration_minutes = rng.randint(15, 180)
        rows.append((appointment_id, treatment_name, cost, duration_minutes))
        treatment_counter[treatment_name] += 1

    conn.executemany(
        """
        INSERT INTO treatments (appointment_id, treatment_name, cost, duration_minutes)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )
    return treatment_counter


def seed_invoices(conn: sqlite3.Connection, rng: random.Random) -> Counter[str]:
    patient_ids = list(range(1, 201))
    invoice_date_start = date.today() - timedelta(days=365)
    invoice_date_end = date.today()

    heavy_patients = patient_ids[:25]
    medium_patients = patient_ids[25:80]
    patient_pool = build_weighted_ids(
        patient_ids,
        heavy_patients,
        medium_patients,
        heavy_weight=8,
        medium_weight=3,
        base_weight=1,
    )

    rows = []
    status_counter: Counter[str] = Counter()
    status_pool = ["Paid"] * 58 + ["Pending"] * 24 + ["Overdue"] * 18

    for _ in range(300):
        patient_id = rng.choice(patient_pool)
        invoice_date = random_date_between(rng, invoice_date_start, invoice_date_end)
        total_amount = round(rng.uniform(50, 5000), 2)
        status = rng.choice(status_pool)

        if status == "Paid":
            paid_amount = total_amount
        elif status == "Pending":
            paid_amount = round(total_amount * rng.uniform(0.0, 0.45), 2)
        else:
            paid_amount = round(total_amount * rng.uniform(0.0, 0.85), 2)

        rows.append((patient_id, invoice_date.isoformat(), total_amount, paid_amount, status))
        status_counter[status] += 1

    conn.executemany(
        """
        INSERT INTO invoices (patient_id, invoice_date, total_amount, paid_amount, status)
        VALUES (?, ?, ?, ?, ?)
        """,
        rows,
    )
    return status_counter


def main() -> None:
    random.seed(SEED)
    rng = random.Random(SEED)

    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        build_schema(conn)
        doctors = seed_doctors(conn, rng)
        patients = seed_patients(conn, rng)
        appointment_ids, appointment_statuses, completed_appointment_ids = seed_appointments(
            conn, rng, patient_count=len(patients), doctor_count=len(doctors)
        )
        seed_treatments(conn, rng, completed_appointment_ids)
        invoice_statuses = seed_invoices(conn, rng)
        conn.commit()

        counts = {
            "patients": conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0],
            "doctors": conn.execute("SELECT COUNT(*) FROM doctors").fetchone()[0],
            "appointments": conn.execute("SELECT COUNT(*) FROM appointments").fetchone()[0],
            "treatments": conn.execute("SELECT COUNT(*) FROM treatments").fetchone()[0],
            "invoices": conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0],
        }
        doctor_load = conn.execute(
            """
            SELECT d.name, COUNT(a.id) AS appointment_count
            FROM doctors d
            LEFT JOIN appointments a ON a.doctor_id = d.id
            GROUP BY d.id
            ORDER BY appointment_count DESC, d.name ASC
            LIMIT 3
            """
        ).fetchall()

    print(
        "Created clinic.db with "
        f"{counts['patients']} patients, {counts['doctors']} doctors, "
        f"{counts['appointments']} appointments, {counts['treatments']} treatments, "
        f"{counts['invoices']} invoices."
    )
    print(
        "Appointments by status: "
        + ", ".join(f"{status}={appointment_statuses[status]}" for status in ["Completed", "Scheduled", "Cancelled", "No-Show"])
    )
    print(
        "Invoices by status: "
        + ", ".join(f"{status}={invoice_statuses[status]}" for status in ["Paid", "Pending", "Overdue"])
    )
    print(
        "Busiest doctors: "
        + "; ".join(f"{name} ({count})" for name, count in doctor_load)
    )


if __name__ == "__main__":
    main()
