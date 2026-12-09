
import sqlite3
from datetime import datetime, date

from modules.database import get_connection


# ==================================================
# 1. EXCEPTION DETECTION RULES
# ==================================================

def detect_exceptions():

    detected = []

    today = date.today()

    with get_connection() as conn:

        shipments = conn.execute("""
            SELECT
                s.shipment_id,
                s.container_number,
                s.destination,
                s.shipment_status,
                s.priority,
                s.expected_delivery,
                s.truck_id,
                s.driver_id,

                t.registration_number,
                t.status AS truck_status,

                d.driver_name,
                d.availability AS driver_availability

            FROM shipments AS s

            LEFT JOIN trucks AS t
                ON s.truck_id = t.truck_id

            LEFT JOIN drivers AS d
                ON s.driver_id = d.driver_id

        """).fetchall()

        for shipment in shipments:

            shipment_id = shipment["shipment_id"]
            container = shipment["container_number"]

            # --------------------------------------
            # RULE 1: OVERDUE SHIPMENT
            # --------------------------------------

            expected_delivery = shipment["expected_delivery"]

            if (
                expected_delivery
                and shipment["shipment_status"] != "Delivered"
            ):

                due_date = date.fromisoformat(expected_delivery)

                if due_date < today:

                    detected.append({
                        "shipment_id": shipment_id,
                        "exception_type": "Overdue Shipment",
                        "severity": "Critical",
                        "description": (
                            f"Container {container} is overdue. "
                            f"Its expected delivery date was "
                            f"{expected_delivery}, but its current "
                            f"status is {shipment['shipment_status']}."
                        )
                    })

            # --------------------------------------
            # RULE 2: TRUCK UNDER MAINTENANCE
            # --------------------------------------

            if shipment["truck_status"] == "Maintenance":

                detected.append({
                    "shipment_id": shipment_id,
                    "exception_type": "Truck Unavailable",
                    "severity": "Critical",
                    "description": (
                        f"Shipment {container} is assigned to truck "
                        f"{shipment['registration_number']}, which "
                        f"is currently under maintenance."
                    )
                })

            # --------------------------------------
            # RULE 3: DRIVER UNAVAILABLE
            # --------------------------------------

            if shipment["driver_availability"] == "Unavailable":

                detected.append({
                    "shipment_id": shipment_id,
                    "exception_type": "Driver Unavailable",
                    "severity": "High",
                    "description": (
                        f"Shipment {container} is assigned to driver "
                        f"{shipment['driver_name']}, who is currently "
                        f"marked as unavailable."
                    )
                })

    return detected


# ==================================================
# 2. SAVE EXCEPTIONS TO DATABASE
# ==================================================

def save_exceptions(exceptions):

    saved_count = 0

    with get_connection() as conn:

        for exception in exceptions:

            # Avoid creating duplicate open exceptions
            existing = conn.execute("""
                SELECT exception_id
                FROM exceptions
                WHERE shipment_id = ?
                AND exception_type = ?
                AND resolution_status = 'Open'
            """, (
                exception["shipment_id"],
                exception["exception_type"]
            )).fetchone()

            if existing:
                continue

            exception_id = (
                f"EXC-{exception['shipment_id']}-"
                f"{exception['exception_type'].upper().replace(' ', '-')}"
            )

            conn.execute("""
                INSERT INTO exceptions (
                    exception_id,
                    shipment_id,
                    exception_type,
                    severity,
                    description,
                    detected_at,
                    resolution_status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                exception_id,
                exception["shipment_id"],
                exception["exception_type"],
                exception["severity"],
                exception["description"],
                datetime.now().isoformat(timespec="seconds"),
                "Open"
            ))

            # Record the detection in the audit log
            conn.execute("""
                INSERT INTO audit_logs (
                    action,
                    entity_type,
                    entity_id,
                    details,
                    performed_at
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                "EXCEPTION_DETECTED",
                "SHIPMENT",
                exception["shipment_id"],
                exception["description"],
                datetime.now().isoformat(timespec="seconds")
            ))

            saved_count += 1

    return saved_count


# ==================================================
# 3. RUN THE COMPLETE DETECTION ENGINE
# ==================================================

def run_exception_engine():

    detected = detect_exceptions()

    saved_count = save_exceptions(detected)

    return {
        "detected_count": len(detected),
        "saved_count": saved_count,
        "exceptions": detected
    }


# ==================================================
# 4. RETRIEVE SAVED EXCEPTIONS
# ==================================================

def get_saved_exceptions():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT
                e.exception_id,
                e.shipment_id,
                s.container_number,
                e.exception_type,
                e.severity,
                e.description,
                e.detected_at,
                e.resolution_status

            FROM exceptions AS e

            LEFT JOIN shipments AS s
                ON e.shipment_id = s.shipment_id

            ORDER BY
                CASE e.severity
                    WHEN 'Critical' THEN 1
                    WHEN 'High' THEN 2
                    WHEN 'Medium' THEN 3
                    ELSE 4
                END,
                e.detected_at DESC

        """).fetchall()

        return [dict(row) for row in rows]
