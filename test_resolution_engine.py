
from modules.exception_engine import get_saved_exceptions

from modules.resolution_engine import (
    get_resolution_options,
    create_resolution_proposal,
    get_resolution_history
)


print("\n====================================")
print(" LEGACYLINK RESOLUTION ENGINE TEST")
print("====================================")

exceptions = get_saved_exceptions()

if not exceptions:
    print("No saved exceptions found.")
    raise SystemExit

# Select the truck-unavailable exception for SHP008.
target = next(
    (
        e for e in exceptions
        if e["shipment_id"] == "SHP008"
        and e["exception_type"] == "Truck Unavailable"
    ),
    None
)

if not target:
    print("Truck-unavailable exception for SHP008 not found.")
    raise SystemExit

print("\n1. INVESTIGATING EXCEPTION")
print("Exception ID:", target["exception_id"])
print("Shipment ID:", target["shipment_id"])
print("Type:", target["exception_type"])

print("\n2. SEARCHING FOR REPLACEMENT RESOURCES")

result = get_resolution_options(target["exception_id"])

print(result["message"])

if not result["success"] or not result["options"]:
    print("No suitable replacement options available.")
    raise SystemExit

for index, option in enumerate(result["options"], start=1):
    print(f"\nOption {index}")
    print("Truck:", option["truck_id"])
    print("Registration:", option["registration_number"])
    print("Capacity:", option["capacity_tonnes"], "tonnes")
    print("Driver:", option["driver_name"])
    print("Driver ID:", option["driver_id"])
    print(
        "Remaining capacity:",
        option["remaining_capacity_tonnes"],
        "tonnes"
    )

# Create a proposal using the first suitable combination.
selected = result["options"][0]

print("\n3. CREATING RESOLUTION PROPOSAL")

proposal = create_resolution_proposal(
    target["exception_id"],
    selected["truck_id"],
    selected["driver_id"]
)

print(proposal["message"])

if proposal["success"]:
    print("Action ID:", proposal["action_id"])

print("\n4. RESOLUTION HISTORY")

for action in get_resolution_history():
    print(
        action["action_id"],
        "|",
        action["shipment_id"],
        "|",
        action["status"]
    )

print("\n====================================")
print(" TEST COMPLETED")
print("====================================")
