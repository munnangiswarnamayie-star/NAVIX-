
from modules.scenario_engine import (
    simulate_shipment_delay,
    get_active_shipments,
    get_scenario_summary
)

from modules.database import get_connection


print("\n====================================")
print(" LEGACYLINK SCENARIO SIMULATOR TEST")
print("====================================")


# 1. Display current scenario summary
print("\n1. CURRENT LOGISTICS SUMMARY")

summary = get_scenario_summary()

for key, value in summary.items():
    print(f"{key}: {value}")


# 2. Display active shipments
print("\n2. ACTIVE SHIPMENTS")

shipments = get_active_shipments()

for shipment in shipments:
    print(
        shipment["shipment_id"],
        "|",
        shipment["destination"],
        "|",
        shipment["shipment_status"]
    )


# 3. Simulate a two-day delay for SHP001
print("\n3. TWO-DAY DELAY SIMULATION")

result = simulate_shipment_delay("SHP001", 2)

print("Success:", result["success"])
print("Message:", result["message"])

if result["success"]:

    shipment = result["shipment"]
    simulation = result["simulation"]

    print("\nSHIPMENT DETAILS")
    print("Shipment ID:", shipment["shipment_id"])
    print("Container:", shipment["container_number"])
    print("Destination:", shipment["destination"])
    print("Priority:", shipment["priority"])

    print("\nSIMULATION RESULTS")
    print("Delay:", simulation["delay_days"], "days")
    print("Original delivery:", simulation["original_delivery_date"])
    print("Simulated delivery:", simulation["simulated_delivery_date"])
    print("Days until simulated delivery:",
          simulation["days_until_simulated_delivery"])
    print("Delivery risk:", simulation["delivery_risk"])
    print("Risk level:", simulation["risk_level"])


# 4. Verify original database record was not modified
print("\n4. DATABASE SAFETY CHECK")

with get_connection() as conn:

    original = conn.execute("""
        SELECT shipment_id, expected_delivery, shipment_status
        FROM shipments
        WHERE shipment_id = 'SHP001'
    """).fetchone()

    print("Original database record:", dict(original))


print("\n====================================")
print(" SCENARIO TEST COMPLETED")
print("====================================")
