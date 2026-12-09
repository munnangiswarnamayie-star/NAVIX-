
from modules.database import (
    initialize_database,
    fetch_dataframe,
    get_table_counts,
    DB_PATH
)


print("\n====================================")
print("       LEGACYLINK AI DATABASE TEST")
print("====================================\n")


# STEP 1: Initialize database
print("Step 1: Initializing database...")

initialize_database()

print("Database initialization successful!")


# STEP 2: Check database location
print("\nStep 2: Database location:")

print(DB_PATH)


# STEP 3: Check table record counts
print("\nStep 3: Checking database records...")

counts = get_table_counts()

for table, count in counts.items():
    print(f"{table:<15} : {count} records")


# STEP 4: Retrieve shipment records
print("\nStep 4: Retrieving shipment records...")

shipments = fetch_dataframe(
    "SELECT * FROM shipments"
)

print(shipments[
    [
        "container_number",
        "origin",
        "destination",
        "cargo_description",
        "shipment_status"
    ]
].to_string(index=False))


# STEP 5: Verify fleet records
print("\nStep 5: Checking fleet records...")

fleet = fetch_dataframe(
    "SELECT registration_number, truck_type, capacity_tonnes, status "
    "FROM trucks"
)

print(fleet.to_string(index=False))


# STEP 6: Final verification
assert counts["trucks"] == 12
assert counts["drivers"] == 12
assert counts["shipments"] == 12

print("\n====================================")
print("DATABASE TEST COMPLETED SUCCESSFULLY!")
print("====================================")
