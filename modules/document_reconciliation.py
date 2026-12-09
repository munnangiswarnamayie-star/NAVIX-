
from modules.database import get_connection


def normalize(value):
    """Normalize text for reliable comparison."""

    if value is None:
        return ""

    return " ".join(str(value).strip().lower().split())


def reconcile_invoice_with_purchase_order(
    extracted_data,
    purchase_order_id
):
    """
    Compare Gemini-extracted invoice data against a
    purchase order stored in the LegacyLink database.

    This function is read-only.
    """

    # 1. Retrieve purchase order and related records
    with get_connection() as conn:

        row = conn.execute("""
            SELECT
                so.supplier_order_id,
                so.ordered_quantity,
                so.received_quantity,
                so.expected_delivery,
                so.order_status,
                s.supplier_name,
                m.material_name,
                m.unit
            FROM supplier_orders so
            JOIN suppliers s
                ON so.supplier_id = s.supplier_id
            JOIN materials m
                ON so.material_id = m.material_id
            WHERE so.supplier_order_id = ?
        """, (purchase_order_id,)).fetchone()

    if not row:
        return {
            "success": False,
            "message": "Purchase order not found."
        }

    purchase_order = dict(row)

    # 2. Prepare comparison results
    comparisons = []

    def compare(field, invoice_value, order_value):

        if invoice_value is None or invoice_value == "":
            status = "Missing in Invoice"

        elif normalize(invoice_value) == normalize(order_value):
            status = "Match"

        else:
            status = "Mismatch"

        comparisons.append({
            "field": field,
            "invoice_value": invoice_value,
            "purchase_order_value": order_value,
            "status": status
        })

    # 3. Compare supplier
    compare(
        "Supplier Name",
        extracted_data.get("supplier_name"),
        purchase_order["supplier_name"]
    )

    # 4. Compare material
    compare(
        "Material Name",
        extracted_data.get("material_name"),
        purchase_order["material_name"]
    )

    # 5. Compare quantity
    invoice_quantity = extracted_data.get("quantity")
    ordered_quantity = float(
        purchase_order["ordered_quantity"]
    )

    if invoice_quantity is None:
        quantity_status = "Missing in Invoice"
    else:
        try:
            quantity_status = (
                "Match"
                if abs(
                    float(invoice_quantity) - ordered_quantity
                ) < 0.000001
                else "Mismatch"
            )
        except (TypeError, ValueError):
            quantity_status = "Invalid Quantity"

    comparisons.append({
        "field": "Ordered Quantity",
        "invoice_value": invoice_quantity,
        "purchase_order_value": ordered_quantity,
        "status": quantity_status
    })

    # 6. Compare purchase order reference
    compare(
        "Purchase Order Reference",
        extracted_data.get("purchase_order_reference"),
        purchase_order["supplier_order_id"]
    )

    # 7. Calculate reconciliation summary
    matched = sum(
        1 for item in comparisons
        if item["status"] == "Match"
    )

    mismatched = sum(
        1 for item in comparisons
        if item["status"] == "Mismatch"
    )

    missing = sum(
        1 for item in comparisons
        if item["status"] == "Missing in Invoice"
    )

    invalid = sum(
        1 for item in comparisons
        if item["status"] == "Invalid Quantity"
    )

    if mismatched or invalid:
        overall_status = "Discrepancy Detected"
    elif missing:
        overall_status = "Incomplete Verification"
    else:
        overall_status = "Verified"

    return {
        "success": True,
        "message": "Invoice reconciliation completed.",

        "purchase_order": {
            "purchase_order_id": purchase_order["supplier_order_id"],
            "supplier_name": purchase_order["supplier_name"],
            "material_name": purchase_order["material_name"],
            "ordered_quantity": ordered_quantity,
            "received_quantity": float(
                purchase_order["received_quantity"]
            ),
            "unit": purchase_order["unit"],
            "order_status": purchase_order["order_status"]
        },

        "summary": {
            "overall_status": overall_status,
            "total_checks": len(comparisons),
            "matched_fields": matched,
            "mismatched_fields": mismatched,
            "missing_fields": missing,
            "invalid_fields": invalid
        },

        "comparisons": comparisons
    }
