
from modules.database import get_connection
from modules.resolution_engine import get_resolution_options


print("\n====================================")
print(" REJECTION TEST RESOURCE SETUP")
print("====================================")

# Add a separate reserve truck and driver for testing.
with get_connection() as conn:

    conn.execute("""
        INSERT OR IGNORE INTO trucks (
            truck_id, registration_number, truck_type,
            capacity_tonnes, fuel_type, status, current_location
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        "TRK014",
        "ECFT-RESERVE-014",
        "Heavy-Duty Trailer",
        32.0,
        "Diesel",
        "Available",
        "Vizag Port"
    ))

    conn.execute("""
        INSERT OR IGNORE INTO drivers (
            driver_id, driver_name, phone_number,
            license_category, availability, assigned_truck
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        "DRV014",
        "Kiran Kumar",
        None,
        "Heavy Vehicle",
        "Available",
        None
    ))

print("Test truck TRK014 and driver DRV014 added.")


# Find the open SHP002 exception.
with get_connection() as conn:
    exception = conn.execute("""
        SELECT exception_id, shipment_id, exception_type
        FROM exceptions
        WHERE shipment_id = 'SHP002'
          AND resolution_status = 'Open'
        LIMIT 1
    """).fetchone()

if not exception:
    print("No open exception found.")
    raise SystemExit


# Retrieve resolution options.
result = get_resolution_options(exception["exception_id"])

print("\n1. RESOLUTION RESULT")
print("Success:", result["success"])
print("Message:", result["message"])

print("\n2. AVAILABLE OPTIONS")

for option in result["options"]:
    print(option)

print("\nTotal suitable combinations:", len(result["options"]))

print("\n====================================")
print(" RESOURCE CHECK COMPLETED")
print("====================================")
