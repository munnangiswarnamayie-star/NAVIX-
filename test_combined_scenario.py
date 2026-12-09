
from modules.database import initialize_database
from modules.combined_scenario_engine import (
    simulate_combined_disruption
)

initialize_database()

print("\n========================================")
print(" LEGACYLINK COMBINED SCENARIO TEST")
print("========================================")

result = simulate_combined_disruption(
    supplier_order_id="PO001",
    delay_days=2
)

if not result["success"]:
    print("Simulation failed:", result["message"])
    raise SystemExit(1)

print("\n1. SCENARIO INFORMATION")

for key, value in result["scenario"].items():
    print(f"{key:<35}: {value}")

print("\n2. COMBINED IMPACT SUMMARY")

for key, value in result["summary"].items():
    print(f"{key:<35}: {value}")

print("\n3. SHIPMENT-LEVEL IMPACT")

for item in result["shipment_impacts"]:
    print(
        f"{item['shipment_id']} | "
        f"{item['destination']} | "
        f"Supplier shortage: {item['supplier_shortage']} | "
        f"Transport delay: {item['transport_delay_days']} days | "
        f"Impact: {item['combined_impact']}"
    )

print("\n4. RECOMMENDATIONS")

for recommendation in result["recommendations"]:
    print("-", recommendation)

print("\n========================================")
print(" COMBINED SCENARIO TEST COMPLETED")
print("========================================")
