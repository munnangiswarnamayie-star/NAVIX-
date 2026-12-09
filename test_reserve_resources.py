
from modules.database import initialize_database, get_connection

initialize_database()

print("\n===== RESERVE RESOURCE VERIFICATION =====")

with get_connection() as conn:

    truck = conn.execute("""
        SELECT *
        FROM trucks
        WHERE truck_id = 'TRK013'
    """).fetchone()

    driver = conn.execute("""
        SELECT *
        FROM drivers
        WHERE driver_id = 'DRV013'
    """).fetchone()

    print("\nRESERVE TRUCK:")
    print(dict(truck) if truck else "Truck not found")

    print("\nRESERVE DRIVER:")
    print(dict(driver) if driver else "Driver not found")

    print("\nTOTAL FLEET COUNTS:")

    print(
        "Trucks:",
        conn.execute("SELECT COUNT(*) FROM trucks").fetchone()[0]
    )

    print(
        "Drivers:",
        conn.execute("SELECT COUNT(*) FROM drivers").fetchone()[0]
    )
