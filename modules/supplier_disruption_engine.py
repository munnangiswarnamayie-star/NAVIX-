
from modules.database import get_connection


def allocate_inventory(requirements, available_inventory):
    """Allocate stock in shipment priority and delivery-date order."""

    remaining = float(available_inventory)
    results = []

    for item in requirements:
        required = float(item["required_quantity"])

        allocated = min(required, remaining)
        shortage = required - allocated
        remaining -= allocated

        results.append({
            "shipment_id": item["shipment_id"],
            "destination": item["destination"],
            "priority": item["priority"],
            "expected_delivery": item["expected_delivery"],
            "required_quantity": required,
            "allocated_inventory": allocated,
            "uncovered_quantity": shortage
        })

    return results


def classify_severity(incremental_shortage, total_requirement):

    if incremental_shortage <= 0:
        return "No Additional Impact"

    impact_percentage = (
        incremental_shortage / total_requirement * 100
        if total_requirement > 0 else 0
    )

    if impact_percentage > 50:
        return "Critical"
    elif impact_percentage > 25:
        return "High"
    elif impact_percentage > 10:
        return "Moderate"

    return "Low"


def generate_recommendations(
    supplier_shortfall,
    uncovered_requirement,
    affected_shipments
):

    recommendations = []

    if supplier_shortfall > 0:
        recommendations.append(
            "Contact the supplier and request an updated delivery commitment."
        )

    if uncovered_requirement > 0:
        recommendations.append(
            "Check alternative suppliers or emergency procurement options."
        )

    if affected_shipments > 0:
        recommendations.append(
            "Prioritize material allocation for critical and high-priority shipments."
        )

    if uncovered_requirement > 0:
        recommendations.append(
            "Review shipment schedules and notify affected operational teams."
        )

    if not recommendations:
        recommendations.append(
            "No additional procurement action is currently required."
        )

    return recommendations


def simulate_supplier_disruption(supplier_order_id):
    """
    Compare baseline and disrupted supplier delivery scenarios.

    Baseline assumes the outstanding supplier quantity arrives.
    Disruption assumes the outstanding quantity is unavailable.

    This function does not modify database records.
    """

    with get_connection() as conn:

        order = conn.execute("""
            SELECT
                so.supplier_order_id,
                so.ordered_quantity,
                so.received_quantity,
                so.expected_delivery,
                so.order_status,
                s.supplier_id,
                s.supplier_name,
                m.material_id,
                m.material_name,
                m.unit
            FROM supplier_orders so
            JOIN suppliers s
                ON so.supplier_id = s.supplier_id
            JOIN materials m
                ON so.material_id = m.material_id
            WHERE so.supplier_order_id = ?
        """, (supplier_order_id,)).fetchone()

        if not order:
            return {
                "success": False,
                "message": "Supplier order not found."
            }

        order = dict(order)

        ordered = float(order["ordered_quantity"])
        received = float(order["received_quantity"])

        if (
            ordered <= 0
            or received < 0
            or received > ordered
        ):
            return {
                "success": False,
                "message": "Invalid supplier order quantities."
            }

        supplier_shortfall = ordered - received

        inventory = conn.execute("""
            SELECT COALESCE(SUM(quantity_on_hand), 0)
            FROM inventory
            WHERE material_id = ?
        """, (order["material_id"],)).fetchone()[0]

        inventory = float(inventory)

        if inventory < 0:
            return {
                "success": False,
                "message": "Invalid inventory quantity."
            }

        rows = conn.execute("""
            SELECT
                smr.shipment_id,
                smr.required_quantity,
                sh.destination,
                sh.priority,
                sh.shipment_status,
                sh.expected_delivery
            FROM shipment_material_requirements smr
            JOIN shipments sh
                ON smr.shipment_id = sh.shipment_id
            WHERE smr.material_id = ?
              AND sh.shipment_status != 'Delivered'
            ORDER BY
                CASE sh.priority
                    WHEN 'High' THEN 1
                    WHEN 'Normal' THEN 2
                    WHEN 'Low' THEN 3
                    ELSE 4
                END,
                sh.expected_delivery
        """, (order["material_id"],)).fetchall()

    requirements = [dict(row) for row in rows]

    for item in requirements:
        quantity = float(item["required_quantity"])

        if quantity < 0:
            return {
                "success": False,
                "message": "Invalid shipment material requirement."
            }

        item["required_quantity"] = quantity

    total_requirement = sum(
        item["required_quantity"]
        for item in requirements
    )

    # BASELINE: outstanding supplier quantity arrives.
    baseline_inventory = inventory + supplier_shortfall

    baseline_results = allocate_inventory(
        requirements,
        baseline_inventory
    )

    # DISRUPTION: outstanding supplier quantity is unavailable.
    disrupted_results = allocate_inventory(
        requirements,
        inventory
    )

    # Compare the two scenarios shipment by shipment.
    shipment_impacts = []

    for baseline, disrupted in zip(
        baseline_results,
        disrupted_results
    ):

        baseline_shortage = baseline["uncovered_quantity"]
        disrupted_shortage = disrupted["uncovered_quantity"]

        incremental_shortage = max(
            0.0,
            disrupted_shortage - baseline_shortage
        )

        if disrupted_shortage == 0:
            impact_status = "Covered"
        elif disrupted["allocated_inventory"] > 0:
            impact_status = "Partially Covered"
        else:
            impact_status = "Uncovered"

        shipment_impacts.append({
            **disrupted,
            "baseline_uncovered_quantity": baseline_shortage,
            "incremental_shortage": incremental_shortage,
            "impact_status": impact_status
        })

    baseline_uncovered = sum(
        item["uncovered_quantity"]
        for item in baseline_results
    )

    disrupted_uncovered = sum(
        item["uncovered_quantity"]
        for item in disrupted_results
    )

    incremental_shortage = max(
        0.0,
        disrupted_uncovered - baseline_uncovered
    )

    affected_shipments = sum(
        1 for item in shipment_impacts
        if item["uncovered_quantity"] > 0
    )

    incrementally_affected_shipments = sum(
        1 for item in shipment_impacts
        if item["incremental_shortage"] > 0
    )

    severity = classify_severity(
        incremental_shortage,
        total_requirement
    )

    recommendations = generate_recommendations(
        supplier_shortfall,
        disrupted_uncovered,
        affected_shipments
    )

    return {
        "success": True,
        "message": "Supplier disruption analysis completed.",

        "supplier": {
            "supplier_id": order["supplier_id"],
            "supplier_name": order["supplier_name"],
            "supplier_order_id": order["supplier_order_id"],
            "order_status": order["order_status"],
            "expected_delivery": order["expected_delivery"]
        },

        "material": {
            "material_id": order["material_id"],
            "material_name": order["material_name"],
            "unit": order["unit"]
        },

        "summary": {
            "ordered_quantity": ordered,
            "received_quantity": received,
            "supplier_shortfall": supplier_shortfall,
            "current_inventory": inventory,
            "baseline_available_inventory": baseline_inventory,
            "total_shipment_requirement": total_requirement,
            "baseline_uncovered_requirement": baseline_uncovered,
            "disrupted_uncovered_requirement": disrupted_uncovered,
            "incremental_shortage": incremental_shortage,
            "affected_shipments": affected_shipments,
            "incrementally_affected_shipments": incrementally_affected_shipments,
            "total_shipments_analysed": len(shipment_impacts),
            "severity": severity
        },

        "shipment_impacts": shipment_impacts,
        "recommendations": recommendations
    }
