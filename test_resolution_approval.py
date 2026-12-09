
from modules.resolution_engine import (
    approve_resolution,
    get_resolution_history
)

from modules.database import get_connection


ACTION_ID = "ACT-9F61612FDB"

print("\n====================================")
print(" LEGACYLINK HUMAN APPROVAL TEST")
print("====================================")


# 1. Display proposal before approval
print("\n1. CHECKING PENDING PROPOSAL")

history = get_resolution_history()

action = next(
    (item for item in history if item["action_id"] == ACTION_ID),
    None
)

if not action:
    print("Proposal not found.")
    raise SystemExit

print("Action ID:", action["action_id"])
print("Shipment:", action["shipment_id"])
print("Truck:", action["proposed_truck_id"])
print("Driver:", action["proposed_driver_id"])
print("Current status:", action["status"])

if action["status"] != "Pending Approval":
    print("This proposal is not pending approval.")
    raise SystemExit


# 2. Approve the proposal
print("\n2. APPROVING RESOLUTION")

result = approve_resolution(
    ACTION_ID,
    "Approved during LegacyLink AI demonstration."
)

print(result["message"])


# 3. Verify shipment reassignment
print("\n3. VERIFYING SHIPMENT REASSIGNMENT")

with get_connection() as conn:

    shipment = conn.execute("""
        SELECT shipment_id, truck_id, driver_id
        FROM shipments
        WHERE shipment_id = 'SHP008'
    """).fetchone()

    truck = conn.execute("""
        SELECT truck_id, status
        FROM trucks
        WHERE truck_id = 'TRK013'
    """).fetchone()

    driver = conn.execute("""
        SELECT driver_id, availability, assigned_truck
        FROM drivers
        WHERE driver_id = 'DRV013'
    """).fetchone()

    print("Shipment:", dict(shipment) if shipment else None)
    print("Truck:", dict(truck) if truck else None)
    print("Driver:", dict(driver) if driver else None)


# 4. Verify exception status
print("\n4. VERIFYING EXCEPTION STATUS")

with get_connection() as conn:
    rows = conn.execute("""
        SELECT exception_type, resolution_status
        FROM exceptions
        WHERE shipment_id = 'SHP008'
    """).fetchall()

    for row in rows:
        print(dict(row))


# 5. Verify audit log
print("\n5. VERIFYING AUDIT LOG")

with get_connection() as conn:
    logs = conn.execute("""
        SELECT action, entity_id, details
        FROM audit_logs
        WHERE action = 'RESOLUTION_APPROVED'
          AND entity_id = 'SHP008'
    """).fetchall()

    for log in logs:
        print(dict(log))


# 6. Verify final action status
print("\n6. FINAL RESOLUTION STATUS")

history = get_resolution_history()

for item in history:
    if item["action_id"] == ACTION_ID:
        print("Action:", item["action_id"])
        print("Status:", item["status"])
        print("Reviewer note:", item["reviewer_note"])


print("\n====================================")
print(" APPROVAL TEST COMPLETED")
print("====================================")
