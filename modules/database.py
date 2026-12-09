
import sqlite3
from pathlib import Path
from datetime import date, timedelta

import pandas as pd


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "legacylink.db"


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_connection():
    """Return a connection to the LegacyLink database."""

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    return connection


# --------------------------------------------------
# CREATE DATABASE TABLES
# --------------------------------------------------

def create_tables():

    with get_connection() as conn:

        conn.executescript("""

        CREATE TABLE IF NOT EXISTS trucks (
            truck_id TEXT PRIMARY KEY,
            registration_number TEXT UNIQUE NOT NULL,
            truck_type TEXT NOT NULL,
            capacity_tonnes REAL NOT NULL,
            fuel_type TEXT NOT NULL,
            status TEXT NOT NULL,
            current_location TEXT
        );


        CREATE TABLE IF NOT EXISTS drivers (
            driver_id TEXT PRIMARY KEY,
            driver_name TEXT NOT NULL,
            phone_number TEXT,
            license_category TEXT,
            availability TEXT NOT NULL,
            assigned_truck TEXT,
            FOREIGN KEY (assigned_truck)
                REFERENCES trucks(truck_id)
        );


        CREATE TABLE IF NOT EXISTS shipments (
            shipment_id TEXT PRIMARY KEY,
            container_number TEXT UNIQUE NOT NULL,
            origin TEXT NOT NULL,
            destination TEXT NOT NULL,
            cargo_description TEXT,
            cargo_weight_tonnes REAL NOT NULL,
            priority TEXT NOT NULL,
            shipment_status TEXT NOT NULL,
            expected_delivery TEXT,
            truck_id TEXT,
            driver_id TEXT,
            FOREIGN KEY (truck_id)
                REFERENCES trucks(truck_id),
            FOREIGN KEY (driver_id)
                REFERENCES drivers(driver_id)
        );


        CREATE TABLE IF NOT EXISTS trips (
            trip_id TEXT PRIMARY KEY,
            shipment_id TEXT NOT NULL,
            truck_id TEXT NOT NULL,
            driver_id TEXT NOT NULL,
            departure_location TEXT NOT NULL,
            destination TEXT NOT NULL,
            distance_km REAL,
            departure_time TEXT,
            expected_arrival TEXT,
            actual_arrival TEXT,
            trip_status TEXT NOT NULL,
            FOREIGN KEY (shipment_id)
                REFERENCES shipments(shipment_id),
            FOREIGN KEY (truck_id)
                REFERENCES trucks(truck_id),
            FOREIGN KEY (driver_id)
                REFERENCES drivers(driver_id)
        );


        CREATE TABLE IF NOT EXISTS fuel_logs (
            fuel_log_id TEXT PRIMARY KEY,
            truck_id TEXT NOT NULL,
            trip_id TEXT,
            fuel_litres REAL NOT NULL,
            fuel_cost REAL NOT NULL,
            recorded_date TEXT NOT NULL,
            FOREIGN KEY (truck_id)
                REFERENCES trucks(truck_id),
            FOREIGN KEY (trip_id)
                REFERENCES trips(trip_id)
        );


        CREATE TABLE IF NOT EXISTS documents (
            document_id TEXT PRIMARY KEY,
            shipment_id TEXT,
            document_type TEXT NOT NULL,
            document_number TEXT,
            document_date TEXT,
            document_status TEXT NOT NULL,
            FOREIGN KEY (shipment_id)
                REFERENCES shipments(shipment_id)
        );


        CREATE TABLE IF NOT EXISTS exceptions (
            exception_id TEXT PRIMARY KEY,
            shipment_id TEXT,
            exception_type TEXT NOT NULL,
            severity TEXT NOT NULL,
            description TEXT NOT NULL,
            detected_at TEXT NOT NULL,
            resolution_status TEXT NOT NULL DEFAULT 'Open',
            FOREIGN KEY (shipment_id)
                REFERENCES shipments(shipment_id)
        );


        CREATE TABLE IF NOT EXISTS audit_logs (
            audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_id TEXT,
            details TEXT,
            performed_at TEXT NOT NULL
        );
        

        CREATE TABLE IF NOT EXISTS suppliers (
            supplier_id TEXT PRIMARY KEY,
            supplier_name TEXT NOT NULL,
            location TEXT,
            supplier_status TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS materials (
            material_id TEXT PRIMARY KEY,
            material_name TEXT UNIQUE NOT NULL,
            unit TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS supplier_orders (
            supplier_order_id TEXT PRIMARY KEY,
            supplier_id TEXT NOT NULL,
            material_id TEXT NOT NULL,
            ordered_quantity REAL NOT NULL,
            received_quantity REAL NOT NULL DEFAULT 0,
            expected_delivery TEXT,
            order_status TEXT NOT NULL,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id),
            FOREIGN KEY (material_id) REFERENCES materials(material_id)
        );

        CREATE TABLE IF NOT EXISTS inventory (
            inventory_id TEXT PRIMARY KEY,
            material_id TEXT NOT NULL,
            warehouse_location TEXT NOT NULL,
            quantity_on_hand REAL NOT NULL,
            FOREIGN KEY (material_id) REFERENCES materials(material_id)
        );

        CREATE TABLE IF NOT EXISTS shipment_material_requirements (
            requirement_id TEXT PRIMARY KEY,
            shipment_id TEXT NOT NULL,
            material_id TEXT NOT NULL,
            required_quantity REAL NOT NULL,
            FOREIGN KEY (shipment_id) REFERENCES shipments(shipment_id),
            FOREIGN KEY (material_id) REFERENCES materials(material_id)
        );


        """)

        conn.commit()


# --------------------------------------------------
# SYNTHETIC FLEET DATA
# --------------------------------------------------

TRUCKS = [

    ("TRK001", "AP31TR1021", "Container Trailer", 30, "Diesel", "Active", "Visakhapatnam Port"),
    ("TRK002", "AP31TR1044", "Heavy Truck", 25, "Diesel", "Active", "Vijayawada"),
    ("TRK003", "AP31TR1088", "Container Trailer", 32, "Diesel", "Active", "Rajahmundry"),
    ("TRK004", "AP31TR1090", "Heavy Truck", 20, "Diesel", "Active", "Visakhapatnam"),
    ("TRK005", "AP31TR1102", "Light Commercial", 8, "Diesel", "Available", "Anakapalle"),
    ("TRK006", "AP31TR1115", "Container Trailer", 30, "Diesel", "Active", "Gajuwaka"),
    ("TRK007", "AP31TR1130", "Heavy Truck", 25, "Diesel", "Available", "Visakhapatnam"),
    ("TRK008", "AP31TR1142", "Container Trailer", 35, "Diesel", "Maintenance", "Fleet Yard"),
    ("TRK009", "AP31TR1156", "Heavy Truck", 20, "Diesel", "Active", "Guntur"),
    ("TRK010", "AP31TR1170", "Container Trailer", 32, "Diesel", "Available", "Visakhapatnam"),
    ("TRK011", "AP31TR1184", "Heavy Truck", 25, "Diesel", "Active", "Chennai"),
    ("TRK012", "AP31TR1199", "Container Trailer", 30, "Diesel", "Available", "Fleet Yard")

]


# --------------------------------------------------
# SYNTHETIC DRIVER DATA
# --------------------------------------------------

DRIVERS = [

    ("DRV001", "Arjun Kumar", "9000001001", "Heavy Vehicle", "Available", "TRK001"),
    ("DRV002", "Ravi Teja", "9000001002", "Heavy Vehicle", "On Trip", "TRK002"),
    ("DRV003", "Suresh Naidu", "9000001003", "Heavy Vehicle", "Available", "TRK003"),
    ("DRV004", "Kiran Reddy", "9000001004", "Heavy Vehicle", "On Trip", "TRK004"),
    ("DRV005", "Manoj Rao", "9000001005", "Light Vehicle", "Available", "TRK005"),
    ("DRV006", "Vijay Kumar", "9000001006", "Heavy Vehicle", "On Trip", "TRK006"),
    ("DRV007", "Prakash Das", "9000001007", "Heavy Vehicle", "Available", "TRK007"),
    ("DRV008", "Ramesh Babu", "9000001008", "Heavy Vehicle", "Unavailable", "TRK008"),
    ("DRV009", "Sai Krishna", "9000001009", "Heavy Vehicle", "On Trip", "TRK009"),
    ("DRV010", "Naveen Kumar", "9000001010", "Heavy Vehicle", "Available", "TRK010"),
    ("DRV011", "Hari Prasad", "9000001011", "Heavy Vehicle", "On Trip", "TRK011"),
    ("DRV012", "Mohan Rao", "9000001012", "Heavy Vehicle", "Available", "TRK012")

]


# --------------------------------------------------
# SYNTHETIC SHIPMENT DATA
# --------------------------------------------------

def get_shipment_data():

    today = date.today()

    return [

        ("SHP001", "ECFT1001", "Vizag Port", "Gajuwaka Warehouse",
         "Industrial Machinery", 22, "High", "In Transit",
         (today + timedelta(days=1)).isoformat(), "TRK001", "DRV001"),

        ("SHP002", "ECFT1002", "Vizag Port", "Vijayawada",
         "Steel Coils", 28, "High", "Delayed",
         (today - timedelta(days=1)).isoformat(), "TRK002", "DRV002"),

        ("SHP003", "ECFT1003", "Vizag Port", "Rajahmundry",
         "Fertilizer", 18, "Normal", "Delivered",
         today.isoformat(), "TRK003", "DRV003"),

        ("SHP004", "ECFT1004", "Vizag Port", "Guntur",
         "Electronic Goods", 15, "Normal", "In Transit",
         (today + timedelta(days=2)).isoformat(), "TRK004", "DRV004"),

        ("SHP005", "ECFT1005", "Vizag Port", "Anakapalle",
         "Food Products", 6, "Low", "Pending",
         (today + timedelta(days=2)).isoformat(), "TRK005", "DRV005"),

        ("SHP006", "ECFT1006", "Vizag Port", "Chennai",
         "Automobile Parts", 24, "High", "In Transit",
         (today + timedelta(days=3)).isoformat(), "TRK006", "DRV006"),

        ("SHP007", "ECFT1007", "Vizag Port", "Hyderabad",
         "Construction Material", 27, "High", "Pending",
         (today + timedelta(days=4)).isoformat(), "TRK007", "DRV007"),

        ("SHP008", "ECFT1008", "Vizag Port", "Vijayawada",
         "Chemical Products", 29, "High", "Pending",
         (today + timedelta(days=3)).isoformat(), "TRK008", "DRV008"),

        ("SHP009", "ECFT1009", "Chennai Port", "Chennai Warehouse",
         "Automobile Components", 16, "Normal", "In Transit",
         (today + timedelta(days=1)).isoformat(), "TRK009", "DRV009"),

        ("SHP010", "ECFT1010", "Chennai Port", "Guntur",
         "Consumer Electronics", 19, "High", "Pending",
         (today + timedelta(days=5)).isoformat(), "TRK010", "DRV010"),

        ("SHP011", "ECFT1011", "Chennai Port", "Nellore",
         "Steel Products", 21, "Normal", "In Transit",
         (today + timedelta(days=2)).isoformat(), "TRK011", "DRV011"),

        ("SHP012", "ECFT1012", "Vizag Port", "Visakhapatnam",
         "Packaging Material", 5, "Low", "Pending",
         (today + timedelta(days=1)).isoformat(), "TRK012", "DRV012")

    ]


# --------------------------------------------------
# SEED THE DATABASE
# --------------------------------------------------

def seed_database():

    with get_connection() as conn:

        existing = conn.execute(
            "SELECT COUNT(*) FROM trucks"
        ).fetchone()[0]

        if existing > 0:
            return

        conn.executemany("""
            INSERT INTO trucks VALUES (?, ?, ?, ?, ?, ?, ?)
        """, TRUCKS)

        conn.executemany("""
            INSERT INTO drivers VALUES (?, ?, ?, ?, ?, ?)
        """, DRIVERS)

        conn.executemany("""
            INSERT INTO shipments VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, get_shipment_data())

        conn.commit()


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

def initialize_database():

    create_tables()
    seed_database()
    add_demo_reserve_resources()


# --------------------------------------------------
# DATA RETRIEVAL HELPERS
# --------------------------------------------------

def fetch_dataframe(query, params=()):

    with get_connection() as conn:

        return pd.read_sql_query(
            query,
            conn,
            params=params
        )


def get_table_counts():

    tables = [
        "trucks",
        "drivers",
        "shipments",
        "trips",
        "fuel_logs",
        "documents",
        "exceptions",
        "audit_logs"
    ]

    counts = {}

    with get_connection() as conn:

        for table in tables:

            result = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()

            counts[table] = result[0]

    return counts

def add_demo_reserve_resources():
    """Add reserve fleet resources for the resolution-engine demo."""

    with get_connection() as conn:

        # Add a reserve heavy-duty truck.
        conn.execute("""
            INSERT OR IGNORE INTO trucks (
                truck_id,
                registration_number,
                truck_type,
                capacity_tonnes,
                fuel_type,
                status,
                current_location
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            "TRK013",
            "ECFT-RESERVE-013",
            "Heavy-Duty Trailer",
            32.0,
            "Diesel",
            "Available",
            "Vizag Port"
        ))

        # Add a reserve heavy-vehicle driver.
        conn.execute("""
            INSERT OR IGNORE INTO drivers (
                driver_id,
                driver_name,
                phone_number,
                license_category,
                availability,
                assigned_truck
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            "DRV013",
            "Arjun Kumar",
            None,
            "Heavy Vehicle",
            "Available",
            None
        ))
