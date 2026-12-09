
from datetime import datetime, timedelta

from modules.database import get_connection


def simulate_shipment_delay(shipment_id, delay_days):
    """Simulate a delay without modifying database records."""

    if (
        not isinstance(delay_days, int)
        or isinstance(delay_days, bool)
        or delay_days < 1
    ):
        return {
            "success": False,
            "message": "Delay must be a positive whole number of days."
        }

    with get_connection() as conn:
        shipment = conn.execute("""
            SELECT
                shipment_id, container_number, origin, destination,
                cargo_description, cargo_weight_tonnes, priority,
                shipment_status, expected_delivery
            FROM shipments
            WHERE shipment_id = ?
        """, (shipment_id,)).fetchone()

    if not shipment:
        return {
            "success": False,
            "message": f"Shipment {shipment_id} was not found."
        }

    shipment = dict(shipment)

    try:
        original_date = datetime.strptime(
            shipment["expected_delivery"], "%Y-%m-%d"
        ).date()
    except (TypeError, ValueError):
        return {
            "success": False,
            "message": "Invalid expected delivery date."
        }

    today = datetime.now().date()
    projected_date = original_date + timedelta(days=delay_days)
    days_until_delivery = (projected_date - today).days
    already_past_due = original_date < today

    return {
        "success": True,
        "message": "Shipment delay simulation completed.",
        "shipment": shipment,
        "simulation": {
            "delay_days": delay_days,
            "original_delivery_date": original_date.isoformat(),
            "simulated_delivery_date": projected_date.isoformat(),
            "days_until_simulated_delivery": days_until_delivery,
            "days_late_vs_commitment": (
                projected_date - original_date
            ).days,
            "commitment_breached": projected_date > original_date,
            "was_already_past_due": already_past_due,
            "delivery_risk": (
                "Already Past Due"
                if already_past_due
                else "Projected Commitment Breach"
            ),
            "risk_level": (
                "Critical"
                if already_past_due
                else "High"
                if shipment["priority"] == "High"
                else "Normal"
            )
        }
    }


def get_active_shipments():
    """Return shipments that have not been delivered."""

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                shipment_id, container_number, destination,
                cargo_description, priority, shipment_status,
                expected_delivery
            FROM shipments
            WHERE shipment_status != 'Delivered'
            ORDER BY expected_delivery
        """).fetchall()

    return [dict(row) for row in rows]


def get_scenario_summary():
    """Return basic shipment counts."""

    with get_connection() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM shipments"
        ).fetchone()[0]

        active = conn.execute("""
            SELECT COUNT(*) FROM shipments
            WHERE shipment_status != 'Delivered'
        """).fetchone()[0]

        delayed = conn.execute("""
            SELECT COUNT(*) FROM shipments
            WHERE shipment_status = 'Delayed'
        """).fetchone()[0]

    return {
        "total_shipments": total,
        "active_shipments": active,
        "delayed_shipments": delayed
    }


def simulate_network_delay(delay_days):
    """Simulate a common delay across all active shipments."""

    if (
        not isinstance(delay_days, int)
        or isinstance(delay_days, bool)
        or delay_days < 1
    ):
        return {
            "success": False,
            "message": "Delay must be a positive whole number of days."
        }

    shipments = get_active_shipments()

    if not shipments:
        return {
            "success": False,
            "message": "No active shipments available."
        }

    today = datetime.now().date()
    results = []

    for shipment in shipments:
        try:
            original_date = datetime.strptime(
                shipment["expected_delivery"], "%Y-%m-%d"
            ).date()
        except (TypeError, ValueError):
            return {
                "success": False,
                "message": (
                    f"Invalid delivery date for "
                    f"{shipment['shipment_id']}."
                )
            }

        projected_date = original_date + timedelta(days=delay_days)
        already_past_due = original_date < today

        results.append({
            "shipment_id": shipment["shipment_id"],
            "container_number": shipment["container_number"],
            "destination": shipment["destination"],
            "priority": shipment["priority"],
            "original_status": shipment["shipment_status"],
            "original_delivery_date": original_date.isoformat(),
            "simulated_delivery_date": projected_date.isoformat(),
            "days_until_delivery": (projected_date - today).days,
            "days_late_vs_commitment": (
                projected_date - original_date
            ).days,
            "commitment_breached": projected_date > original_date,
            "was_already_past_due": already_past_due,
            "delivery_risk": (
                "Already Past Due"
                if already_past_due
                else "Projected Commitment Breach"
            )
        })

    return {
        "success": True,
        "message": "Network-wide delay simulation completed.",
        "scenario": {
            "delay_days": delay_days,
            "simulation_date": today.isoformat(),
            "affected_shipments": len(results),
            "high_priority_shipments": sum(
                1 for item in results
                if item["priority"] == "High"
            ),
            "commitment_breaches": sum(
                1 for item in results
                if item["commitment_breached"]
            ),
            "already_past_due_shipments": sum(
                1 for item in results
                if item["was_already_past_due"]
            ),
            "shipments": results
        }
    }
