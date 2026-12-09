
import json

from modules.database import get_connection
from modules.config import get_gemini_client, GEMINI_MODEL


def fetch_rows(conn, query):
    cursor = conn.execute(query)
    columns = [col[0] for col in cursor.description]
    return [
        dict(zip(columns, row))
        for row in cursor.fetchall()
    ]


def get_operational_context():

    with get_connection() as conn:

        context = {
            "shipments": fetch_rows(
                conn,
                """
                SELECT shipment_id, container_number, origin,
                       destination, cargo_description,
                       cargo_weight_tonnes, priority,
                       shipment_status, expected_delivery,
                       truck_id, driver_id
                FROM shipments
                ORDER BY expected_delivery
                LIMIT 30
                """
            ),

            "fleet": fetch_rows(
                conn,
                """
                SELECT truck_id, registration_number,
                       truck_type, capacity_tonnes,
                       status, current_location
                FROM trucks
                """
            ),

            "drivers": fetch_rows(
                conn,
                """
                SELECT driver_id, driver_name,
                       availability, assigned_truck
                FROM drivers
                """
            ),

            "exceptions": fetch_rows(
                conn,
                """
                SELECT exception_id, shipment_id,
                       exception_type, severity,
                       description, resolution_status
                FROM exceptions
                ORDER BY detected_at DESC
                LIMIT 30
                """
            ),

            "suppliers": fetch_rows(
                conn,
                """
                SELECT supplier_id, supplier_name,
                       location, supplier_status
                FROM suppliers
                """
            ),

            "supplier_orders": fetch_rows(
                conn,
                """
                SELECT supplier_order_id, supplier_id,
                       material_id, ordered_quantity,
                       received_quantity, expected_delivery,
                       order_status
                FROM supplier_orders
                """
            ),

            "inventory": fetch_rows(
                conn,
                """
                SELECT inventory_id, material_id,
                       warehouse_location, quantity_on_hand
                FROM inventory
                """
            ),
            "material_requirements": fetch_rows(
                conn,
                """
                SELECT
                       smr.requirement_id,
                       smr.shipment_id,
                       s.container_number,
                       s.destination,
                       s.priority,
                       s.shipment_status,
                       smr.material_id,
                       m.material_name,
                       smr.required_quantity
                FROM shipment_material_requirements smr
                JOIN shipments s
                     ON smr.shipment_id = s.shipment_id
                JOIN materials m
                     ON smr.material_id = m.material_id
                ORDER BY s.expected_delivery
                """
            )

            
        }

    
    # Calculate material-level supply and demand exposure
    material_analysis = {}

    material_ids = set()

    for item in context["material_requirements"]:
        material_ids.add(item["material_id"])

    for item in context["inventory"]:
        material_ids.add(item["material_id"])

    for item in context["supplier_orders"]:
        material_ids.add(item["material_id"])

    for material_id in material_ids:

        requirements = [
            item for item in context["material_requirements"]
            if item["material_id"] == material_id
        ]

        inventory_records = [
            item for item in context["inventory"]
            if item["material_id"] == material_id
        ]

        supplier_orders = [
            item for item in context["supplier_orders"]
            if item["material_id"] == material_id
        ]

        total_demand = sum(
            float(item["required_quantity"] or 0)
            for item in requirements
        )

        current_inventory = sum(
            float(item["quantity_on_hand"] or 0)
            for item in inventory_records
        )

        outstanding_supply = sum(
            max(
                float(item["ordered_quantity"] or 0)
                - float(item["received_quantity"] or 0),
                0
            )
            for item in supplier_orders
        )

        current_uncovered_demand = max(
            total_demand - current_inventory, 0
        )

        projected_remaining_deficit = max(
            total_demand - current_inventory - outstanding_supply,
            0
        )

        material_analysis[material_id] = {
            "total_shipment_demand": total_demand,
            "current_inventory": current_inventory,
            "outstanding_supplier_quantity": outstanding_supply,
            "current_uncovered_demand": current_uncovered_demand,
            "projected_remaining_deficit": projected_remaining_deficit,
            "affected_shipments": requirements
        }

    context["material_supply_analysis"] = material_analysis

    return context



def ask_logistics_copilot(question):

    if not question or not question.strip():
        return "Please enter a question."

    context = get_operational_context()

    client = get_gemini_client()

    if client is None:
        return "Gemini connection is unavailable. Check your API configuration."

    prompt = f"""
You are LegacyLink AI's Grounded Logistics Copilot.

Your responsibility is to answer logistics and supply chain
questions using the operational database context supplied below.

RULES:

1. Use only the supplied operational records.
2. Never invent shipment IDs, supplier details, quantities,
   dates, statistics or operational events.
3. If information is unavailable, explicitly say so.
4. Distinguish between actual recorded values and simulations.
5. Explain important operational risks clearly.
6. Provide concise, structured answers.
7. Recommend actions only as suggestions, not as completed actions.
8. Never claim that you modified database records.
9. If the question requires unavailable information,
   acknowledge the limitation.

ADDITIONAL OPERATIONAL INTELLIGENCE RULES:

1. Use material_requirements to identify which shipments need a material.
2. Connect supplier_orders, inventory and material_requirements when answering supply shortage questions.
3. Calculate total shipment demand by summing required_quantity for the relevant material.
4. Clearly distinguish:
   - Current inventory
   - Outstanding supplier quantity
   - Total shipment demand
   - Uncovered demand
5. Identify affected shipment IDs, destinations and priorities when the records support it.
6. Never assume that outstanding supplier quantities have already arrived.
7. If a value cannot be calculated from the provided records, explicitly say so.
8. Distinguish database facts and calculated values from AI recommendations.

SUPPLY SHORTAGE CALCULATION RULES:

1. Use material_supply_analysis as the authoritative source
   for calculated material quantities.

2. Clearly distinguish:
   - Total shipment demand
   - Current inventory
   - Outstanding supplier quantity
   - Current uncovered demand
   - Projected remaining deficit

3. Projected remaining deficit assumes all outstanding
   supplier quantities arrive in full and are usable.

4. Identify affected shipment IDs and priorities using
   affected_shipments.

5. Do not describe projected supply as already received.

6. Do not recalculate these values differently from
   the supplied material_supply_analysis.

OPERATIONAL DATABASE CONTEXT:

{json.dumps(context, indent=2, default=str)}

USER QUESTION:

{question}

Provide a clear and useful answer grounded in the records.
"""

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt
        )

        if response.text:
            return response.text

        return "The AI returned an empty response. Please try again."

    except Exception as error:
        return f"Copilot error: {str(error)}"
