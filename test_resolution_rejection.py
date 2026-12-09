
from modules.resolution_engine import (
    reject_resolution,
    get_resolution_history
)

from modules.database import get_connection


ACTION_ID = "ACT-9D61252C21"

print("\n====================================")
print(" LEGACYLINK RESOLUTION REJECTION TEST")
print("====================================")


# 1. Check proposal status
print("\n1. CHECKING PROPOSAL")

history = get_resolution_history()

action = next(
    (item for item in history if item["action_id"] == ACTION_ID),
    None
)

if not action:
    print("Proposal not found.")
    raise SystemExit

print("Action ID:", action["action_id"])
print("Current status:", action["status"])

# Do not reject it again if already rejected.
if action["status"] == "Pending Approval":
    result = reject_resolution(
        ACTION_ID,
        "Rejected during LegacyLink AI demonstration."
    )
    print("\nRejection result:", result["message"])

elif action["status"] == "Rejected":
    print("\nProposal was already rejected.")

else:
    print("\nUnexpected proposal status:", action["status"])
    raise SystemExit


# 2. Verify original shipment assignment
print("\n2. VERIFYING ORIGINAL SHIPMENT ASSIGNMENT")

with get_connection() as conn:
    shipment = conn.execute("""
        SELECT shipment_id, truck_id, driver_id,
               shipment_status
        FROM shipments
        WHERE shipment_id = 'SHP002'
    """).fetchone()

    print(dict(shipment) if shipment else None)


# 3. Verify proposed resources remain available
print("\n3. VERIFYING RESOURCE STATUS")

with get_connection() as conn:

    truck = conn.execute("""
        SELECT truck_id, status
        FROM trucks
        WHERE truck_id = 'TRK014'
    """).fetchone()

    driver = conn.execute("""
        SELECT driver_id, availability, assigned_truck
        FROM drivers
        WHERE driver_id = 'DRV014'
    """).fetchone()

    print("Truck:", dict(truck) if truck else None)
    print("Driver:", dict(driver) if driver else None)


# 4. Verify rejection audit log
print("\n4. VERIFYING REJECTION AUDIT LOG")

with get_connection() as conn:

    logs = conn.execute("""
        SELECT action, entity_id, details
        FROM audit_logs
        WHERE action = 'RESOLUTION_REJECTED'
          AND entity_id = 'SHP002'
    """).fetchall()

    for log in logs:
        print(dict(log))


# 5. Verify final proposal status
print("\n5. FINAL RESOLUTION STATUS")

history = get_resolution_history()

for item in history:
    if item["action_id"] == ACTION_ID:
        print("Action:", item["action_id"])
        print("Status:", item["status"])
        print("Reviewer note:", item["reviewer_note"])


print("\n====================================")
print(" REJECTION TEST COMPLETED")
print("====================================")
