"""Report builders and CSV / Excel (.xlsx) exporters reusing verified analytics services."""
import csv
import io
from datetime import date
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from sqlalchemy.orm import Session

from app.services import customers as customers_svc
from app.services import products as products_svc
from app.services import regions as regions_svc
from app.services import sales as sales_svc

REPORT_TYPES = {"sales", "customers", "products", "regions"}


def get_report_data(
    db: Session,
    report_type: str,
    start: date = date(2017, 1, 1),
    end: date = date(2018, 8, 31),
) -> dict:
    """Return structured title, subtitle, columns, and rows for preview or file export."""
    rt = report_type.strip().lower()
    if rt == "sales":
        rows = sales_svc.get_trend(db, start=start, end=end, granularity="month")
        return {
            "report_type": "sales",
            "title": "Monthly Sales Performance Report",
            "subtitle": f"Valid paid orders ({start} to {end}), freight excluded",
            "columns": ["period", "orders", "revenue", "avg_order_value"],
            "headers": ["Month", "Orders", "Revenue (BRL)", "Avg Order Value (BRL)"],
            "rows": rows,
        }

    if rt == "customers":
        rows = customers_svc.get_segments(db)
        return {
            "report_type": "customers",
            "title": "Customer Segmentation Report",
            "subtitle": "Rule-based RFM segments (R$ 300 spend / 180-day recency thresholds)",
            "columns": ["segment", "customers", "revenue", "avg_spend", "avg_recency_days"],
            "headers": ["Segment", "Unique Customers", "Revenue (BRL)", "Avg Spend (BRL)", "Avg Recency (Days)"],
            "rows": rows,
        }

    if rt == "products":
        rows = products_svc.get_category_performance(db)
        return {
            "report_type": "products",
            "title": "Product Category Performance Report",
            "subtitle": "All active categories ranked by valid revenue with deduplicated order ratings",
            "columns": ["category", "orders", "items_sold", "avg_price", "avg_review", "revenue"],
            "headers": ["Category", "Orders", "Units Sold", "Avg Price (BRL)", "Avg Review (1-5)", "Revenue (BRL)"],
            "rows": rows,
        }

    if rt == "regions":
        rows = regions_svc.get_state_performance(db)
        return {
            "report_type": "regions",
            "title": "Regional State Performance Report",
            "subtitle": "State-level revenue, unique customers, AOV, and delivery performance across Brazil",
            "columns": [
                "state",
                "customers",
                "orders",
                "avg_order_value",
                "avg_delivery_days",
                "late_delivery_pct",
                "revenue_share_pct",
                "revenue",
            ],
            "headers": [
                "State",
                "Unique Customers",
                "Orders",
                "AOV (BRL)",
                "Avg Delivery (Days)",
                "Late Delivery (%)",
                "Revenue Share (%)",
                "Revenue (BRL)",
            ],
            "rows": rows,
        }

    raise ValueError(f"Unsupported report type: {report_type}")


def render_csv(report: dict) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(report["headers"])
    cols = report["columns"]
    for row in report["rows"]:
        writer.writerow([row.get(c) if row.get(c) is not None else "" for c in cols])
    return buf.getvalue().encode("utf-8-sig")


def render_xlsx(report: dict) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = report["report_type"].capitalize()[:31]

    # Title block
    ws.append([report["title"]])
    ws["A1"].font = Font(size=14, bold=True, color="064E3B")
    ws.append([report["subtitle"]])
    ws["A2"].font = Font(size=10, italic=True, color="475569")
    ws.append([])

    # Header row
    header_row_idx = 4
    ws.append(report["headers"])
    header_fill = PatternFill(start_color="059669", end_color="059669", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    for col_idx in range(1, len(report["headers"]) + 1):
        cell = ws.cell(row=header_row_idx, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font

    # Data rows
    cols = report["columns"]
    for row in report["rows"]:
        ws.append([row.get(c) for c in cols])

    # Auto-fit column widths
    for col in ws.columns:
        col_letter = col[0].column_letter
        max_len = 0
        for cell in col:
            if cell.row in (1, 2):
                continue
            val = str(cell.value or "")
            if len(val) > max_len:
                max_len = len(val)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()