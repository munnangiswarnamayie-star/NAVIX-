
from pathlib import Path
from reportlab.pdfgen import canvas

from modules.document_intelligence import analyze_document

# 1. Generate a synthetic logistics invoice
data_folder = Path("data")
data_folder.mkdir(exist_ok=True)

pdf_path = data_folder / "demo_invoice.pdf"

pdf = canvas.Canvas(str(pdf_path))

pdf.setFont("Helvetica-Bold", 18)
pdf.drawString(60, 790, "SUPPLIER INVOICE")

pdf.setFont("Helvetica", 11)

invoice_details = [
    "Supplier: Coastal Industrial Supplies",
    "Invoice Number: CSI-2026-1045",
    "Invoice Date: 08-12-2026",
    "Due Date: 15-12-2026",
    "Purchase Order Reference: PO001",
    "Customer: EastCoast Freight & Transport",
    "",
    "Material: Steel Coils",
    "Quantity: 100",
    "Unit: Tonnes",
    "Unit Price: 45000 INR",
    "Total Amount: 4500000 INR",
    "",
    "Payment Terms: Net 7 Days",
    "Delivery Location: Visakhapatnam Warehouse"
]

y_position = 750

for line in invoice_details:

    pdf.drawString(60, y_position, line)
    y_position -= 30

pdf.save()

print("\nDemo invoice created:", pdf_path)

# 2. Send document to Gemini
print("\n========================================")
print(" LEGACYLINK DOCUMENT INTELLIGENCE TEST")
print("========================================")

result = analyze_document(
    pdf_path,
    document_type="invoice"
)

if not result["success"]:
    print("\nDOCUMENT ANALYSIS FAILED")
    print(result["message"])
    raise SystemExit(1)

print("\n1. DOCUMENT INFORMATION")
print("Document:", result["document_name"])
print("Pages:", result["page_count"])
print("Type:", result["document_type"])

print("\n2. AI EXTRACTED INFORMATION")

for key, value in result["extracted_data"].items():
    print(f"{key:<30}: {value}")

print("\n========================================")
print(" DOCUMENT INTELLIGENCE TEST COMPLETED")
print("========================================")