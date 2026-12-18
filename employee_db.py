import csv
import sqlite3
from contextlib import closing
from math import isfinite
from pathlib import Path


DATABASE_FILE = Path(__file__).resolve().with_name("sales_performance.db")
FIELD_TYPES = {
    "Employee_Name": str,
    "Gender": str,
    "Department": str,
    "Region": str,
    "Sales_Channel": str,
    "Experience_Years": float,
    "Working_Hours_Per_Day": float,
    "Calls_Made": int,
    "Leads_Generated": int,
    "Training_Level": str,
    "Access_to_Resources": str,
    "Motivation_Level": str,
    "Sales_Target": float,
    "Revenue_Generated": float,
    "Customer_Satisfaction": float,
    "Conversion_Rate": float,
}
SQL_TYPES = {str: "TEXT", int: "INTEGER", float: "REAL"}
FIELD_DEFINITIONS = ", ".join(
    f"{field} {SQL_TYPES[kind]}" for field, kind in FIELD_TYPES.items()
)
FIELD_NAMES = ", ".join(FIELD_TYPES)
PLACEHOLDERS = ", ".join("?" for field in FIELD_TYPES)
ASSIGNMENTS = ", ".join(f"{field} = ?" for field in FIELD_TYPES)
INSERT_EMPLOYEE = f"INSERT INTO employee ({FIELD_NAMES}) VALUES ({PLACEHOLDERS})"


def employee_values(record):
    if not record["Employee_Name"] or not record["Employee_Name"].strip():
        raise ValueError("Employee name is required.")

    values = []
    for field, kind in FIELD_TYPES.items():
        value = record[field]
        if isinstance(value, str):
            value = value.strip() or None
        if value is not None and kind is not str:
            number = float(value)
            if not isfinite(number) or (kind is int and not number.is_integer()):
                raise ValueError(f"Enter a valid number for {field.replace('_', ' ').lower()}.")
            value = kind(number)
        values.append(value)
    return tuple(values)


def table_exists(connection):
    return connection.execute(
        "SELECT 1 FROM sqlite_schema WHERE type = 'table' AND name = 'employee'"
    ).fetchone() is not None


def initialize_database(csv_path):
    with closing(sqlite3.connect(DATABASE_FILE)) as connection, connection:
        if table_exists(connection):
            return

        # Create and seed the table together so failed or concurrent starts cannot duplicate rows.
        connection.execute("BEGIN IMMEDIATE")
        if table_exists(connection):
            return

        with csv_path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            if not FIELD_TYPES.keys() <= set(reader.fieldnames or []):
                raise ValueError("The CSV is missing one or more employee fields.")
            records = [employee_values(record) for record in reader]

        connection.execute(f"""
            CREATE TABLE employee (
                Employee_ID INTEGER PRIMARY KEY AUTOINCREMENT,
                {FIELD_DEFINITIONS},
                CHECK (Employee_Name IS NOT NULL AND length(trim(Employee_Name)) > 0)
            ) STRICT
        """)
        connection.executemany(INSERT_EMPLOYEE, records)


def list_employees():
    with closing(sqlite3.connect(DATABASE_FILE)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute("SELECT * FROM employee ORDER BY Employee_ID")
        return [dict(row) for row in rows]


def find_employee(employee_id):
    with closing(sqlite3.connect(DATABASE_FILE)) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            "SELECT * FROM employee WHERE Employee_ID = ?", (employee_id,)
        ).fetchone()
        return dict(row) if row is not None else None


def create_employee(record):
    with closing(sqlite3.connect(DATABASE_FILE)) as connection, connection:
        cursor = connection.execute(INSERT_EMPLOYEE, employee_values(record))
        return cursor.lastrowid


def update_employee(employee_id, record):
    with closing(sqlite3.connect(DATABASE_FILE)) as connection, connection:
        cursor = connection.execute(
            f"UPDATE employee SET {ASSIGNMENTS} WHERE Employee_ID = ?",
            (*employee_values(record), employee_id),
        )
        return cursor.rowcount == 1


def delete_employee(employee_id):
    with closing(sqlite3.connect(DATABASE_FILE)) as connection, connection:
        cursor = connection.execute("DELETE FROM employee WHERE Employee_ID = ?", (employee_id,))
        return cursor.rowcount == 1
