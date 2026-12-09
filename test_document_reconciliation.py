
from modules.document_intelligence import analyze_document
from modules.document_reconciliation import (
    reconcile_invoice_with_purchase_order
)

print("\n========================================")
print(" LEGACYLINK INVOICE RECONCILIATION")
print("========================================")

# 1. Analyze invoice using Gemini
document_result = analyze_document(
    "data/demo_invoice.pdf",
    document_type="invoice"
)

if not document_result["success"]:
    print("Document analysis failed:")
    print(document_result["message"])
    raise SystemExit(1)

# 2. Reconcile extracted information against PO001
result = reconcile_invoice_with_purchase_order(
    extracted_data=document_result["extracted_data"],
    purchase_order_id="PO001"
)

if not result["success"]:
    print("Reconciliation failed:")
    print(result["message"])
    raise SystemExit(1)

# 3. Display comparison
print("\n1. PURCHASE ORDER")
print(result["purchase_order"])

print("\n2. FIELD-BY-FIELD VERIFICATION")

for item in result["comparisons"]:

    print(
        f"{item['field']:<30} | "
        f"Invoice: {item['invoice_value']} | "
        f"PO: {item['purchase_order_value']} | "
        f"Result: {item['status']}"
    )

# 4. Display summary
print("\n3. RECONCILIATION SUMMARY")

for key, value in result["summary"].items():
    print(f"{key:<30}: {value}")

print("\n========================================")
print(" RECONCILIATION COMPLETED")
print("========================================")
