
from modules.scenario_engine import simulate_network_delay
from modules.database import get_connection


print("\n====================================")
print(" LEGACYLINK NETWORK DELAY SIMULATION")
print("====================================")


# 1. Run a hypothetical two-day network delay
print("\n1. RUNNING NETWORK-WIDE SCENARIO")

result = simulate_network_delay(2)

print("Success:", result["success"])
print("Message:", result["message"])

if not result["success"]:
    raise SystemExit


scenario = result["scenario"]


# 2. Display overall impact
print("\n2. NETWORK IMPACT SUMMARY")

print("Simulation date:", scenario["simulation_date"])
print("Delay introduced:", scenario["delay_days"], "days")
print("Affected shipments:", scenario["affected_shipments"])
print("High-priority shipments:", scenario["high_priority_shipments"])
print("Projected overdue shipments:",
      scenario["commitment_breaches"])


# 3. Display shipment-level impact
print("\n3. INDIVIDUAL SHIPMENT IMPACT")

for item in scenario["shipments"]:

    print(
        item["shipment_id"],
        "| Destination:", item["destination"],
        "| Priority:", item["priority"],
        "| Original date:", item["original_delivery_date"],
        "| Simulated date:", item["simulated_delivery_date"],
        "| Risk:", item["delivery_risk"]
    )


# 4. Verify original database records remain unchanged
print("\n4. DATABASE SAFETY VERIFICATION")

with get_connection() as conn:

    rows = conn.execute("""
        SELECT shipment_id, expected_delivery, shipment_status
        FROM shipments
        WHERE shipment_status != 'Delivered'
        ORDER BY expected_delivery
    """).fetchall()

    print("Active shipment records in database:", len(rows))

    for row in rows:
        print(dict(row))


print("\n====================================")
print(" NETWORK SIMULATION TEST COMPLETED")
print("====================================")
