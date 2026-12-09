
from modules.database import fetch_dataframe


# --------------------------------------------------
# DASHBOARD KPI DATA
# --------------------------------------------------

def get_dashboard_metrics():
    """Retrieve live KPI values from the SQLite database."""

    shipments = fetch_dataframe(
        "SELECT shipment_status FROM shipments"
    )

    trucks = fetch_dataframe(
        "SELECT status FROM trucks"
    )

    metrics = {
        "total_shipments": len(shipments),

        "delayed_shipments": int(
            (shipments["shipment_status"] == "Delayed").sum()
        ),

        "in_transit_shipments": int(
            (shipments["shipment_status"] == "In Transit").sum()
        ),

        "pending_shipments": int(
            (shipments["shipment_status"] == "Pending").sum()
        ),

        "delivered_shipments": int(
            (shipments["shipment_status"] == "Delivered").sum()
        ),

        "total_trucks": len(trucks),

        "active_trucks": int(
            (trucks["status"] == "Active").sum()
        ),

        "available_trucks": int(
            (trucks["status"] == "Available").sum()
        ),

        "maintenance_trucks": int(
            (trucks["status"] == "Maintenance").sum()
        )
    }

    return metrics


# --------------------------------------------------
# SHIPMENT STATUS DATA
# --------------------------------------------------

def get_shipment_status_data():

    return fetch_dataframe("""
        SELECT
            shipment_status,
            COUNT(*) AS shipment_count
        FROM shipments
        GROUP BY shipment_status
        ORDER BY shipment_count DESC
    """)


# --------------------------------------------------
# FLEET STATUS DATA
# --------------------------------------------------

def get_fleet_status_data():

    return fetch_dataframe("""
        SELECT
            status,
            COUNT(*) AS truck_count
        FROM trucks
        GROUP BY status
        ORDER BY truck_count DESC
    """)


# --------------------------------------------------
# SHIPMENT TABLE DATA
# --------------------------------------------------

def get_shipment_table():

    return fetch_dataframe("""
        SELECT
            s.shipment_id,
            s.container_number,
            s.origin,
            s.destination,
            s.cargo_description,
            s.cargo_weight_tonnes,
            s.priority,
            s.shipment_status,
            s.expected_delivery,
            t.registration_number,
            d.driver_name

        FROM shipments AS s

        LEFT JOIN trucks AS t
            ON s.truck_id = t.truck_id

        LEFT JOIN drivers AS d
            ON s.driver_id = d.driver_id

        ORDER BY
            CASE s.shipment_status
                WHEN 'Delayed' THEN 1
                WHEN 'In Transit' THEN 2
                WHEN 'Pending' THEN 3
                WHEN 'Delivered' THEN 4
                ELSE 5
            END,
            s.expected_delivery
    """)


# --------------------------------------------------
# FLEET TABLE DATA
# --------------------------------------------------

def get_fleet_table():

    return fetch_dataframe("""
        SELECT
            t.truck_id,
            t.registration_number,
            t.truck_type,
            t.capacity_tonnes,
            t.fuel_type,
            t.status,
            t.current_location,
            d.driver_name,
            d.availability AS driver_availability

        FROM trucks AS t

        LEFT JOIN drivers AS d
            ON t.truck_id = d.assigned_truck

        ORDER BY t.truck_id
    """)
