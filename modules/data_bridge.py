
import sqlite3
import pandas as pd

from modules.database import get_connection

SUPPORTED_TABLES = {
    "shipments": [
        "shipment_id", "container_number", "origin", "destination",
        "cargo_description", "cargo_weight_tonnes", "priority",
        "shipment_status", "expected_delivery", "truck_id", "driver_id"
    ],
    "trucks": [
        "truck_id", "registration_number", "truck_type",
        "capacity_tonnes", "fuel_type", "status", "current_location"
    ],
    "drivers": [
        "driver_id", "driver_name", "phone_number",
        "license_category", "availability", "assigned_truck"
    ],
    "suppliers": [
        "supplier_id", "supplier_name", "location", "supplier_status"
    ],
    "supplier_orders": [
        "supplier_order_id", "supplier_id", "material_id",
        "ordered_quantity", "received_quantity",
        "expected_delivery", "order_status"
    ],
    "inventory": [
        "inventory_id", "material_id",
        "warehouse_location", "quantity_on_hand"
    ]
}

NUMERIC_COLUMNS = {
    "cargo_weight_tonnes",
    "capacity_tonnes",
    "ordered_quantity",
    "received_quantity",
    "quantity_on_hand"
}

def normalize_column_name(name):
    return str(name).strip().lower().replace(" ", "_")

def prepare_import(dataframe, table_name):
    if table_name not in SUPPORTED_TABLES:
        raise ValueError("Unsupported database table.")

    df = dataframe.copy()
    df.columns = [normalize_column_name(c) for c in df.columns]

    allowed_columns = SUPPORTED_TABLES[table_name]

    # Keep only recognized database columns.
    df = df.loc[:, df.columns.isin(allowed_columns)]

    if df.empty:
        raise ValueError("No recognized database columns found.")

    required_columns = {
        "shipments": [
            "shipment_id", "container_number", "origin",
            "destination", "cargo_weight_tonnes",
            "priority", "shipment_status"
        ],
        "trucks": [
            "truck_id", "registration_number", "truck_type",
            "capacity_tonnes", "fuel_type", "status"
        ],
        "drivers": [
            "driver_id", "driver_name", "availability"
        ],
        "suppliers": [
            "supplier_id", "supplier_name", "supplier_status"
        ],
        "supplier_orders": [
            "supplier_order_id", "supplier_id", "material_id",
            "ordered_quantity", "received_quantity", "order_status"
        ],
        "inventory": [
            "inventory_id", "material_id",
            "warehouse_location", "quantity_on_hand"
        ]
    }[table_name]

    missing_columns = [
        col for col in required_columns if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            "Missing required columns: " + ", ".join(missing_columns)
        )

    # Remove fully empty rows.
    df = df.dropna(how="all").copy()

    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].apply(
                lambda value: value.strip()
                if isinstance(value, str) else value
            )

    issues = []

    # Required-value validation.
    valid_mask = pd.Series(True, index=df.index)

    for col in required_columns:
        mask = df[col].notna() & (df[col].astype(str).str.strip() != "")
        for idx in df.index[~mask]:
            issues.append(f"Row {idx + 2}: Missing required value '{col}'.")
        valid_mask &= mask

    df = df.loc[valid_mask].copy()

    # Numeric validation.
    for col in NUMERIC_COLUMNS.intersection(df.columns):
        converted = pd.to_numeric(df[col], errors="coerce")
        invalid = converted.isna()

        for idx in df.index[invalid]:
            issues.append(f"Row {idx + 2}: Invalid numeric value in '{col}'.")

        df[col] = converted
        df = df.loc[~invalid].copy()

    # Reject duplicate primary keys within the uploaded file.
    primary_key = allowed_columns[0]
    duplicate_mask = df[primary_key].duplicated(keep="first")

    for idx in df.index[duplicate_mask]:
        issues.append(f"Row {idx + 2}: Duplicate ID in uploaded file.")

    df = df.loc[~duplicate_mask].copy()

    # Validate references against existing database records.
    reference_checks = {
        "shipments": {
            "truck_id": ("trucks", "truck_id"),
            "driver_id": ("drivers", "driver_id")
        },
        "drivers": {
            "assigned_truck": ("trucks", "truck_id")
        },
        "supplier_orders": {
            "supplier_id": ("suppliers", "supplier_id"),
            "material_id": ("materials", "material_id")
        },
        "inventory": {
            "material_id": ("materials", "material_id")
        }
    }

    with get_connection() as conn:
        for column, (ref_table, ref_column) in reference_checks.get(
            table_name, {}
        ).items():

            if column not in df.columns:
                continue

            values = df[column].dropna()
            existing = {
                row[0] for row in conn.execute(
                    f"SELECT {ref_column} FROM {ref_table}"
                ).fetchall()
            }

            invalid_indices = df.index[
                df[column].notna() & ~df[column].isin(existing)
            ]

            for idx in invalid_indices:
                issues.append(
                    f"Row {idx + 2}: Unknown {column} reference."
                )

            df = df.drop(index=invalid_indices)

    # Detect IDs already present in the database.
    with get_connection() as conn:
        existing_ids = {
            row[0] for row in conn.execute(
                f"SELECT {primary_key} FROM {table_name}"
            ).fetchall()
        }

    existing_mask = df[primary_key].isin(existing_ids)

    for idx in df.index[existing_mask]:
        issues.append(
            f"Row {idx + 2}: ID already exists in database; skipped."
        )

    df = df.loc[~existing_mask].copy()

    return df, issues

def import_records(table_name, dataframe):
    if table_name not in SUPPORTED_TABLES:
        raise ValueError("Unsupported database table.")

    if dataframe.empty:
        return 0

    allowed_columns = SUPPORTED_TABLES[table_name]
    columns = [c for c in dataframe.columns if c in allowed_columns]

    if not columns:
        raise ValueError("No valid columns available for import.")

    placeholders = ", ".join(["?"] * len(columns))
    column_sql = ", ".join(columns)

    query = (
        f"INSERT INTO {table_name} ({column_sql}) "
        f"VALUES ({placeholders})"
    )

    records = [
        tuple(
            None if pd.isna(value) else value
            for value in row
        )
        for row in dataframe[columns].itertuples(index=False, name=None)
    ]

    with get_connection() as conn:
        try:
            conn.execute("BEGIN")
            conn.executemany(query, records)
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return len(records)