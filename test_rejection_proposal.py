
from modules.database import get_connection
from modules.resolution_engine import (
    get_resolution_options,
    create_resolution_proposal,
    get_resolution_history
)


print("\n====================================")
print(" RESOLUTION REJECTION PROPOSAL TEST")
print("====================================")

# 1. Find the open SHP002 exception
with get_connection() as conn:
    exception = conn.execute("""
        SELECT exception_id
        FROM exceptions
        WHERE shipment_id = 'SHP002'
          AND resolution_status = 'Open'
        LIMIT 1
    """).fetchone()

if not exception:
    print("No open exception found.")
    raise SystemExit

exception_id = exception["exception_id"]

# 2. Get suitable replacement options
result = get_resolution_options(exception_id)

if not result["success"] or not result["options"]:
    print("No suitable replacement options.")
    print(result["message"])
    raise SystemExit

option = result["options"][0]

truck_id = option["truck_id"]
driver_id = option["driver_id"]

print("\n1. SELECTED REPLACEMENT")
print("Truck:", truck_id)
print("Driver:", driver_id)

# 3. Create a pending proposal
proposal = create_resolution_proposal(
    exception_id,
    truck_id,
    driver_id
)

print("\n2. PROPOSAL RESULT")
print(proposal)

if not proposal.get("success"):
    print("Proposal creation failed.")
    raise SystemExit

# 4. Identify the pending action
history = get_resolution_history()

pending_action = next(
    (
        item for item in history
        if item["shipment_id"] == "SHP002"
        and item["status"] == "Pending Approval"
    ),
    None
)

if not pending_action:
    print("Pending proposal could not be located.")
    raise SystemExit

print("\n3. PENDING PROPOSAL")
print("Action ID:", pending_action["action_id"])
print("Shipment:", pending_action["shipment_id"])
print("Truck:", pending_action["proposed_truck_id"])
print("Driver:", pending_action["proposed_driver_id"])
print("Status:", pending_action["status"])

print("\n====================================")
print(" PROPOSAL TEST COMPLETED")
print("====================================")
