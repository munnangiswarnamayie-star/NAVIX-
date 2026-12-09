
from modules.database import initialize_database
from modules.supplier_disruption_engine import (
    simulate_supplier_disruption
)

initialize_database()

print("\n====================================")
print(" LEGACYLINK SUPPLIER DISRUPTION TEST")
print("====================================")

result = simulate_supplier_disruption("PO001")

if not result["success"]:
    print("Simulation failed:", result["message"])
    raise SystemExit(1)

summary = result["summary"]

print("\n1. SUPPLIER INFORMATION")
print("Supplier:", result["supplier"]["supplier_name"])
print("Material:", result["material"]["material_name"])

print("\n2. DISRUPTION SUMMARY")

for key, value in summary.items():
    print(f"{key:<35}: {value}")

print("\n3. INDIVIDUAL SHIPMENT IMPACT")

for item in result["shipment_impacts"]:

    print(
        f"{item['shipment_id']} | "
        f"{item['destination']} | "
        f"Priority: {item['priority']} | "
        f"Required: {item['required_quantity']} | "
        f"Allocated: {item['allocated_inventory']} | "
        f"Uncovered: {item['uncovered_quantity']} | "
        f"Impact: {item['impact_status']}"
    )

print("\n====================================")
print(" SUPPLIER DISRUPTION TEST COMPLETED")
print("====================================")
