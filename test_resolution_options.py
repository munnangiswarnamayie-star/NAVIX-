
from modules.exception_engine import get_saved_exceptions
from modules.resolution_engine import get_resolution_options

exceptions = get_saved_exceptions()

target = next(
    (
        e for e in exceptions
        if e["shipment_id"] == "SHP008"
        and e["exception_type"] == "Truck Unavailable"
    ),
    None
)

if not target:
    print("Target exception not found.")
    raise SystemExit

result = get_resolution_options(target["exception_id"])

print("\n===== VERIFIED REPLACEMENT OPTIONS =====")
print(result["message"])

for option in result["options"]:
    print(
        option["truck_id"],
        "|",
        option["registration_number"],
        "|",
        option["driver_id"],
        "|",
        option["driver_name"]
    )
