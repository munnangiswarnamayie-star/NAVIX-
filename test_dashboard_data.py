
from modules.dashboard_data import (
    get_dashboard_metrics,
    get_shipment_status_data,
    get_fleet_status_data,
    get_shipment_table,
    get_fleet_table
)

print("\n====================================")
print("    LEGACYLINK DASHBOARD DATA TEST")
print("====================================\n")

print("1. LIVE DASHBOARD METRICS")

metrics = get_dashboard_metrics()

for name, value in metrics.items():
    print(f"{name:<25}: {value}")


print("\n2. SHIPMENT STATUS BREAKDOWN")

print(get_shipment_status_data().to_string(index=False))


print("\n3. FLEET STATUS BREAKDOWN")

print(get_fleet_status_data().to_string(index=False))


print("\n4. SHIPMENT TABLE PREVIEW")

print(get_shipment_table().head().to_string(index=False))


print("\n5. FLEET TABLE PREVIEW")

print(get_fleet_table().head().to_string(index=False))


print("\n====================================")
print("DASHBOARD DATA TEST COMPLETED!")
print("====================================")
