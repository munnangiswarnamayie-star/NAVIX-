
from modules.database import get_connection, initialize_database

initialize_database()

with get_connection() as conn:

    # 1. Add supplier
    conn.execute("""
        INSERT OR IGNORE INTO suppliers (
            supplier_id,
            supplier_name,
            location,
            supplier_status
        )
        VALUES (?, ?, ?, ?)
    """, (
        "SUP001",
        "Coastal Industrial Supplies",
        "Visakhapatnam",
        "Active"
    ))

    # 2. Add material
    conn.execute("""
        INSERT OR IGNORE INTO materials (
            material_id,
            material_name,
            unit
        )
        VALUES (?, ?, ?)
    """, (
        "MAT001",
        "Steel Coils",
        "tonnes"
    ))

    # 3. Add supplier order
    conn.execute("""
        INSERT OR IGNORE INTO supplier_orders (
            supplier_order_id,
            supplier_id,
            material_id,
            ordered_quantity,
            received_quantity,
            expected_delivery,
            order_status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        "PO001",
        "SUP001",
        "MAT001",
        100.0,
        60.0,
        "2026-12-10",
        "Partially Received"
    ))

    # 4. Add warehouse inventory
    conn.execute("""
        INSERT OR IGNORE INTO inventory (
            inventory_id,
            material_id,
            warehouse_location,
            quantity_on_hand
        )
        VALUES (?, ?, ?, ?)
    """, (
        "INV001",
        "MAT001",
        "Visakhapatnam Warehouse",
        20.0
    ))

    # 5. Link material requirements to shipments
    requirements = [
        ("REQ001", "SHP002", "MAT001", 30.0),
        ("REQ002", "SHP007", "MAT001", 25.0),
        ("REQ003", "SHP010", "MAT001", 20.0)
    ]

    conn.executemany("""
        INSERT OR IGNORE INTO shipment_material_requirements (
            requirement_id,
            shipment_id,
            material_id,
            required_quantity
        )
        VALUES (?, ?, ?, ?)
    """, requirements)

    conn.commit()

print("\n====================================")
print(" LEGACYLINK SUPPLIER DATA SETUP")
print("====================================")

with get_connection() as conn:

    for table in [
        "suppliers",
        "materials",
        "supplier_orders",
        "inventory",
        "shipment_material_requirements"
    ]:
        count = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"{table:<35}: {count}")

print("\nSupplier demo data inserted successfully.")
