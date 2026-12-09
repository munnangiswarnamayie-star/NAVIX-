
from modules.database import get_connection
from modules.scenario_engine import simulate_network_delay
from modules.supplier_disruption_engine import (
    simulate_supplier_disruption
)


def simulate_combined_disruption(
    supplier_order_id,
    delay_days
):
    """Combine supplier and transport disruption simulations."""

    if (
        not isinstance(delay_days, int)
        or isinstance(delay_days, bool)
        or delay_days < 0
    ):
        return {
            "success": False,
            "message": "Delay must be a non-negative whole number."
        }

    # 1. Supplier disruption
    supplier_result = simulate_supplier_disruption(
        supplier_order_id
    )

    if not supplier_result["success"]:
        return {
            "success": False,
            "message": supplier_result["message"]
        }

    # 2. Network-wide transport disruption
    delay_result = simulate_network_delay(delay_days)

    if not delay_result["success"]:
        return {
            "success": False,
            "message": delay_result["message"]
        }

    # 3. Extract actual result structures
    supplier_impacts = {
        item["shipment_id"]: item
        for item in supplier_result["shipment_impacts"]
    }

    transport_shipments = (
        delay_result["scenario"]["shipments"]
    )

    transport_impacts = {
        item["shipment_id"]: item
        for item in transport_shipments
    }

    # 4. Retrieve active shipment records
    with get_connection() as conn:

        rows = conn.execute("""
            SELECT
                shipment_id,
                destination,
                priority,
                shipment_status,
                expected_delivery
            FROM shipments
            WHERE shipment_status != 'Delivered'
        """).fetchall()

    active_shipments = {
        row["shipment_id"]: dict(row)
        for row in rows
    }

    # 5. Combine shipment-level impacts
    combined_impacts = []

    for shipment_id, shipment in active_shipments.items():

        supplier = supplier_impacts.get(shipment_id)
        transport = transport_impacts.get(shipment_id)

        if supplier is None and transport is None:
            continue

        supplier_shortage = (
            supplier["uncovered_quantity"]
            if supplier else 0.0
        )

        incremental_shortage = (
            supplier["incremental_shortage"]
            if supplier else 0.0
        )

        transport_affected = (
            transport is not None
            and delay_days > 0
        )

        supplier_affected = (
            supplier is not None
            and supplier_shortage > 0
        )

        if supplier_affected and transport_affected:
            combined_status = "Supplier + Transport"
        elif supplier_affected:
            combined_status = "Supplier Disruption"
        elif transport_affected:
            combined_status = "Transport Delay"
        else:
            combined_status = "No Additional Impact"

        combined_impacts.append({

            "shipment_id": shipment_id,
            "destination": shipment["destination"],
            "priority": shipment["priority"],

            "supplier_shortage": supplier_shortage,
            "incremental_supplier_shortage": incremental_shortage,

            "transport_delay_days": (
                delay_days if transport_affected else 0
            ),

            "simulated_delivery_date": (
                transport["simulated_delivery_date"]
                if transport else shipment["expected_delivery"]
            ),

            "delivery_risk": (
                transport["delivery_risk"]
                if transport else "No Simulated Transport Impact"
            ),

            "commitment_breached": (
                transport["commitment_breached"]
                if transport else False
            ),

            "supplier_affected": supplier_affected,
            "transport_affected": transport_affected,
            "combined_impact": combined_status
        })

    # 6. Calculate combined impact metrics
    supplier_affected_count = sum(
        1 for item in combined_impacts
        if item["supplier_affected"]
    )

    transport_affected_count = sum(
        1 for item in combined_impacts
        if item["transport_affected"]
    )

    overlapping_count = sum(
        1 for item in combined_impacts
        if (
            item["supplier_affected"]
            and item["transport_affected"]
        )
    )

    commitment_breaches = sum(
        1 for item in combined_impacts
        if item["commitment_breached"]
    )

    recommendations = []

    if supplier_affected_count:
        recommendations.append(
            "Escalate the supplier shortfall and investigate "
            "alternative material procurement."
        )

    if transport_affected_count:
        recommendations.append(
            f"Review transport schedules and contingency plans "
            f"for the {delay_days}-day network delay."
        )

    if overlapping_count:
        recommendations.append(
            "Prioritize shipments affected by both supplier "
            "shortages and transport delays."
        )

    if commitment_breaches:
        recommendations.append(
            "Review customer delivery commitments for shipments "
            "with projected delivery breaches."
        )

    if not recommendations:
        recommendations.append(
            "No additional operational impact detected."
        )

    # 7. Return combined result
    return {
        "success": True,
        "message": "Combined disruption simulation completed.",

        "scenario": {
            "supplier_order_id": supplier_order_id,
            "supplier_name": supplier_result["supplier"]["supplier_name"],
            "material": supplier_result["material"]["material_name"],
            "network_delay_days": delay_days
        },

        "summary": {
            "supplier_affected_shipments": supplier_affected_count,
            "transport_affected_shipments": transport_affected_count,
            "shipments_affected_by_both": overlapping_count,
            "total_unique_affected_shipments": len(combined_impacts),
            "incremental_material_shortage": (
                supplier_result["summary"]["incremental_shortage"]
            ),
            "projected_commitment_breaches": commitment_breaches,
            "supplier_disruption_severity": (
                supplier_result["summary"]["severity"]
            )
        },

        "shipment_impacts": combined_impacts,
        "recommendations": recommendations,

        "supplier_analysis": supplier_result,
        "transport_analysis": delay_result
    }
