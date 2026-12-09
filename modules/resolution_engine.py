
import uuid
from datetime import datetime

from modules.database import get_connection


def initialize_resolution_table():
    """Create the resolution action table."""

    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS resolution_actions (
                action_id TEXT PRIMARY KEY,
                exception_id TEXT NOT NULL,
                shipment_id TEXT NOT NULL,
                proposed_truck_id TEXT NOT NULL,
                proposed_driver_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending Approval',
                proposal_details TEXT,
                created_at TEXT NOT NULL,
                reviewed_at TEXT,
                reviewer_note TEXT
            )
        """)


def get_exception_investigation(exception_id):
    """Retrieve exception and related shipment, truck and driver details."""

    with get_connection() as conn:
        row = conn.execute("""
            SELECT
                e.exception_id,
                e.shipment_id,
                e.exception_type,
                e.severity,
                e.description,
                e.resolution_status,

                s.container_number,
                s.origin,
                s.destination,
                s.cargo_description,
                s.cargo_weight_tonnes,
                s.priority,
                s.shipment_status,
                s.expected_delivery,
                s.truck_id,
                s.driver_id,

                t.registration_number,
                t.status AS truck_status,

                d.driver_name,
                d.availability AS driver_availability

            FROM exceptions e
            JOIN shipments s
                ON e.shipment_id = s.shipment_id
            LEFT JOIN trucks t
                ON s.truck_id = t.truck_id
            LEFT JOIN drivers d
                ON s.driver_id = d.driver_id

            WHERE e.exception_id = ?
        """, (exception_id,)).fetchone()

        return dict(row) if row else None


def get_resolution_options(exception_id):
    """Find available replacement trucks and unassigned drivers."""

    investigation = get_exception_investigation(exception_id)

    if not investigation:
        return {
            "success": False,
            "message": "Exception was not found.",
            "investigation": None,
            "options": []
        }

    if investigation["resolution_status"] != "Open":
        return {
            "success": False,
            "message": "This exception is not open for resolution.",
            "investigation": investigation,
            "options": []
        }

    shipment_id = investigation["shipment_id"]
    cargo_weight = investigation["cargo_weight_tonnes"]
    origin = investigation["origin"]

    with get_connection() as conn:

        trucks = conn.execute("""
            SELECT
                truck_id,
                registration_number,
                truck_type,
                capacity_tonnes,
                current_location
            FROM trucks
            WHERE status = 'Available'
              AND capacity_tonnes >= ?
            ORDER BY
                CASE
                    WHEN current_location = ? THEN 0
                    ELSE 1
                END,
                capacity_tonnes ASC
        """, (cargo_weight, origin)).fetchall()

        drivers = conn.execute("""
            SELECT
                driver_id,
                driver_name,
                license_category,
                availability,
                assigned_truck
            FROM drivers
            WHERE availability = 'Available'
              AND assigned_truck IS NULL
            ORDER BY driver_name
        """).fetchall()

        occupied = conn.execute("""
            SELECT truck_id, driver_id
            FROM shipments
            WHERE shipment_id != ?
              AND shipment_status IN (
                  'Pending',
                  'In Transit',
                  'Delayed'
              )
        """, (shipment_id,)).fetchall()

    occupied_trucks = {
        row["truck_id"]
        for row in occupied
        if row["truck_id"]
    }

    occupied_drivers = {
        row["driver_id"]
        for row in occupied
        if row["driver_id"]
    }

    trucks = [
        dict(truck)
        for truck in trucks
        if truck["truck_id"] not in occupied_trucks
    ]

    drivers = [
        dict(driver)
        for driver in drivers
        if driver["driver_id"] not in occupied_drivers
    ]

    options = []

    for truck in trucks:
        for driver in drivers:
            options.append({
                "truck_id": truck["truck_id"],
                "registration_number": truck["registration_number"],
                "truck_type": truck["truck_type"],
                "capacity_tonnes": truck["capacity_tonnes"],
                "current_location": truck["current_location"],
                "driver_id": driver["driver_id"],
                "driver_name": driver["driver_name"],
                "license_category": driver["license_category"],
                "cargo_weight_tonnes": cargo_weight,
                "remaining_capacity_tonnes": (
                    truck["capacity_tonnes"] - cargo_weight
                )
            })

    return {
        "success": True,
        "message": (
            f"{len(options)} suitable truck-driver combinations found."
            if options
            else "No suitable available truck-driver combinations found."
        ),
        "investigation": investigation,
        "options": options[:10]
    }


def create_resolution_proposal(exception_id, truck_id, driver_id):
    """Create a pending reassignment proposal without changing shipments."""

    initialize_resolution_table()

    investigation = get_exception_investigation(exception_id)

    if not investigation:
        return {
            "success": False,
            "message": "Exception was not found."
        }

    if investigation["resolution_status"] != "Open":
        return {
            "success": False,
            "message": "Only open exceptions can be proposed for resolution."
        }

    shipment_id = investigation["shipment_id"]
    cargo_weight = investigation["cargo_weight_tonnes"]

    with get_connection() as conn:

        truck = conn.execute("""
            SELECT *
            FROM trucks
            WHERE truck_id = ?
              AND status = 'Available'
              AND capacity_tonnes >= ?
        """, (truck_id, cargo_weight)).fetchone()

        driver = conn.execute("""
            SELECT *
            FROM drivers
            WHERE driver_id = ?
              AND availability = 'Available'
              AND assigned_truck IS NULL
        """, (driver_id,)).fetchone()

        if not truck or not driver:
            return {
                "success": False,
                "message": (
                    "The selected truck or driver is unavailable, "
                    "already assigned, or unsuitable."
                )
            }

        conflict = conn.execute("""
            SELECT shipment_id
            FROM shipments
            WHERE shipment_id != ?
              AND shipment_status IN (
                  'Pending',
                  'In Transit',
                  'Delayed'
              )
              AND (
                  truck_id = ?
                  OR driver_id = ?
              )
            LIMIT 1
        """, (shipment_id, truck_id, driver_id)).fetchone()

        if conflict:
            return {
                "success": False,
                "message": (
                    "A selected resource is already assigned "
                    "to another active shipment."
                )
            }

        pending = conn.execute("""
            SELECT action_id
            FROM resolution_actions
            WHERE exception_id = ?
              AND status = 'Pending Approval'
        """, (exception_id,)).fetchone()

        if pending:
            return {
                "success": False,
                "message": (
                    "A resolution proposal is already pending "
                    "approval for this exception."
                ),
                "action_id": pending["action_id"]
            }

        action_id = f"ACT-{uuid.uuid4().hex[:10].upper()}"

        details = (
            f"Proposed reassignment for {shipment_id}: "
            f"Truck {truck_id}, Driver {driver_id}."
        )

        conn.execute("""
            INSERT INTO resolution_actions (
                action_id,
                exception_id,
                shipment_id,
                proposed_truck_id,
                proposed_driver_id,
                status,
                proposal_details,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            action_id,
            exception_id,
            shipment_id,
            truck_id,
            driver_id,
            "Pending Approval",
            details,
            datetime.now().isoformat(timespec="seconds")
        ))

    return {
        "success": True,
        "action_id": action_id,
        "message": (
            "Resolution proposal created. "
            "Human approval is required."
        )
    }


def approve_resolution(
    action_id,
    reviewer_note="Approved by operations manager"
):
    """Approve a pending proposal and apply the reassignment."""

    initialize_resolution_table()

    with get_connection() as conn:

        action = conn.execute("""
            SELECT *
            FROM resolution_actions
            WHERE action_id = ?
        """, (action_id,)).fetchone()

        if not action:
            return {
                "success": False,
                "message": "Resolution action was not found."
            }

        if action["status"] != "Pending Approval":
            return {
                "success": False,
                "message": "This action has already been reviewed."
            }

        exception = conn.execute("""
            SELECT *
            FROM exceptions
            WHERE exception_id = ?
        """, (action["exception_id"],)).fetchone()

        if not exception or exception["resolution_status"] != "Open":
            return {
                "success": False,
                "message": "The associated exception is no longer open."
            }

        shipment = conn.execute("""
            SELECT *
            FROM shipments
            WHERE shipment_id = ?
        """, (action["shipment_id"],)).fetchone()

        if not shipment:
            return {
                "success": False,
                "message": "Associated shipment was not found."
            }

        truck = conn.execute("""
            SELECT *
            FROM trucks
            WHERE truck_id = ?
              AND status = 'Available'
              AND capacity_tonnes >= ?
        """, (
            action["proposed_truck_id"],
            shipment["cargo_weight_tonnes"]
        )).fetchone()

        driver = conn.execute("""
            SELECT *
            FROM drivers
            WHERE driver_id = ?
              AND availability = 'Available'
              AND assigned_truck IS NULL
        """, (action["proposed_driver_id"],)).fetchone()

        if not truck or not driver:
            return {
                "success": False,
                "message": (
                    "Approval blocked. The proposed truck or driver "
                    "is no longer available."
                )
            }

        conflict = conn.execute("""
            SELECT shipment_id
            FROM shipments
            WHERE shipment_id != ?
              AND shipment_status IN (
                  'Pending',
                  'In Transit',
                  'Delayed'
              )
              AND (
                  truck_id = ?
                  OR driver_id = ?
              )
            LIMIT 1
        """, (
            action["shipment_id"],
            action["proposed_truck_id"],
            action["proposed_driver_id"]
        )).fetchone()

        if conflict:
            return {
                "success": False,
                "message": (
                    "Approval blocked. A proposed resource is "
                    "assigned to another active shipment."
                )
            }

        now = datetime.now().isoformat(timespec="seconds")

        # Apply the approved shipment reassignment.
        conn.execute("""
            UPDATE shipments
            SET truck_id = ?,
                driver_id = ?
            WHERE shipment_id = ?
        """, (
            action["proposed_truck_id"],
            action["proposed_driver_id"],
            action["shipment_id"]
        ))

        conn.execute("""
            UPDATE trucks
            SET status = 'Active'
            WHERE truck_id = ?
        """, (action["proposed_truck_id"],))

        conn.execute("""
            UPDATE drivers
            SET availability = 'Assigned',
                assigned_truck = ?
            WHERE driver_id = ?
        """, (
            action["proposed_truck_id"],
            action["proposed_driver_id"]
        ))

        # Resolve the truck and driver exceptions for this shipment.
        conn.execute("""
            UPDATE exceptions
            SET resolution_status = 'Resolved'
            WHERE shipment_id = ?
              AND resolution_status = 'Open'
              AND exception_type IN (
                  'Truck Unavailable',
                  'Driver Unavailable'
              )
        """, (action["shipment_id"],))

        conn.execute("""
            UPDATE resolution_actions
            SET status = 'Approved',
                reviewed_at = ?,
                reviewer_note = ?
            WHERE action_id = ?
        """, (now, reviewer_note, action_id))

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
            "RESOLUTION_APPROVED",
            "SHIPMENT",
            action["shipment_id"],
            (
                f"Approved reassignment. "
                f"Truck: {action['proposed_truck_id']}; "
                f"Driver: {action['proposed_driver_id']}; "
                f"Action: {action_id}; "
                f"Reviewer note: {reviewer_note}"
            ),
            now
        ))

    return {
        "success": True,
        "message": "Resolution approved and reassignment applied.",
        "action_id": action_id
    }


def reject_resolution(
    action_id,
    reviewer_note="Rejected by operations manager"
):
    """Reject a pending proposal without changing shipment records."""

    initialize_resolution_table()

    with get_connection() as conn:

        action = conn.execute("""
            SELECT *
            FROM resolution_actions
            WHERE action_id = ?
        """, (action_id,)).fetchone()

        if not action:
            return {
                "success": False,
                "message": "Resolution action was not found."
            }

        if action["status"] != "Pending Approval":
            return {
                "success": False,
                "message": "This action has already been reviewed."
            }

        now = datetime.now().isoformat(timespec="seconds")

        conn.execute("""
            UPDATE resolution_actions
            SET status = 'Rejected',
                reviewed_at = ?,
                reviewer_note = ?
            WHERE action_id = ?
        """, (now, reviewer_note, action_id))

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
            "RESOLUTION_REJECTED",
            "SHIPMENT",
            action["shipment_id"],
            (
                f"Resolution proposal {action_id} rejected. "
                f"Reason: {reviewer_note}"
            ),
            now
        ))

    return {
        "success": True,
        "message": "Resolution proposal rejected.",
        "action_id": action_id
    }


def get_resolution_history():
    """Retrieve all resolution proposals and their review status."""

    initialize_resolution_table()

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                action_id,
                exception_id,
                shipment_id,
                proposed_truck_id,
                proposed_driver_id,
                status,
                proposal_details,
                created_at,
                reviewed_at,
                reviewer_note
            FROM resolution_actions
            ORDER BY created_at DESC
        """).fetchall()

        return [dict(row) for row in rows]
