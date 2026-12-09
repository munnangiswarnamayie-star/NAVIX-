
from modules.exception_engine import (
    run_exception_engine,
    get_saved_exceptions
)

print("\n====================================")
print("  LEGACYLINK EXCEPTION ENGINE TEST")
print("====================================\n")


# STEP 1: Run detection engine

print("STEP 1: Running exception detection...\n")

result = run_exception_engine()

print("New exceptions detected:", result["detected_count"])

print("New exceptions saved:", result["saved_count"])


# STEP 2: Show detected exceptions

print("\nSTEP 2: Detection results\n")

for exception in result["exceptions"]:

    print("------------------------------------")

    print("Shipment:", exception["shipment_id"])

    print("Type:", exception["exception_type"])

    print("Severity:", exception["severity"])

    print("Description:", exception["description"])


# STEP 3: Retrieve saved exceptions

print("\nSTEP 3: Saved database exceptions\n")

saved = get_saved_exceptions()

for exception in saved:

    print("------------------------------------")

    print("Exception ID:", exception["exception_id"])

    print("Container:", exception["container_number"])

    print("Type:", exception["exception_type"])

    print("Severity:", exception["severity"])

    print("Status:", exception["resolution_status"])


# STEP 4: Verify database audit logs

from modules.database import get_table_counts

counts = get_table_counts()

print("\nSTEP 4: Database verification")

print("Total exceptions:", counts["exceptions"])

print("Total audit records:", counts["audit_logs"])

print("\n====================================")
print("EXCEPTION ENGINE TEST COMPLETED!")
print("====================================")
