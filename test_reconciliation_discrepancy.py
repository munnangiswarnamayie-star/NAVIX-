
from pathlib import Path
from reportlab.pdfgen import canvas

from modules.document_intelligence import analyze_document
from modules.document_reconciliation import (
    reconcile_invoice_with_purchase_order
)

# 1. Create a deliberately incorrect invoice
data_folder = Path("data")
data_folder.mkdir(exist_ok=True)

pdf_path = data_folder / "discrepancy_invoice.pdf"

pdf = canvas.Canvas(str(pdf_path))

pdf.setFont("Helvetica-Bold", 18)
pdf.drawString(60, 790, "SUPPLIER INVOICE")

pdf.setFont("Helvetica", 11)

details = [
    "Supplier: Coastal Industrial Supplies",
    "Invoice Number: CSI-2026-1046",
    "Invoice Date: 08-12-2026",
    "Purchase Order Reference: PO001",
    "Customer: EastCoast Freight & Transport",
    "Material: Steel Coils",
    "Quantity: 120",
    "Unit: Tonnes",
    "Unit Price: 45000 INR",
    "Total Amount: 5400000 INR"
]

y = 750

for line in details:
    pdf.drawString(60, y, line)
    y -= 30

pdf.save()

print("\nDiscrepancy invoice created:", pdf_path)

# 2. Extract invoice using Gemini
document_result = analyze_document(
    pdf_path,
    document_type="invoice"
)

if not document_result["success"]:
    print("Document analysis failed:")
    print(document_result["message"])
    raise SystemExit(1)

# 3. Reconcile against PO001
result = reconcile_invoice_with_purchase_order(
    extracted_data=document_result["extracted_data"],
    purchase_order_id="PO001"
)

if not result["success"]:
    print("Reconciliation failed:", result["message"])
    raise SystemExit(1)

# 4. Display detected discrepancies
print("\n========================================")
print(" LEGACYLINK DISCREPANCY DETECTION")
print("========================================")

for item in result["comparisons"]:
    print(
        f"{item['field']:<30} | "
        f"Invoice: {item['invoice_value']} | "
        f"PO: {item['purchase_order_value']} | "
        f"Result: {item['status']}"
    )

print("\nRECONCILIATION SUMMARY")

for key, value in result["summary"].items():
    print(f"{key:<30}: {value}")

# 5. Verify expected detection
summary = result["summary"]

if (
    summary["overall_status"] == "Discrepancy Detected"
    and summary["mismatched_fields"] >= 1
):
    print("\nSUCCESS: Invoice discrepancy detected.")
else:
    print("\nTEST FAILED: Expected discrepancy was not detected.")
    raise SystemExit(1)

print("\n========================================")
print(" DISCREPANCY TEST COMPLETED")
print("========================================")
