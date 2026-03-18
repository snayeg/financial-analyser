"""
PDF report generator using ReportLab Platypus.
"""
import io
from datetime import datetime
from typing import Optional

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether,
)
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT


# ── Colour palette (Bloomberg-ish in greyscale for print) ────────────────────
C_BLACK = colors.HexColor("#0a0a0a")
C_DARK  = colors.HexColor("#1a1a1a")
C_MID   = colors.HexColor("#444444")
C_LIGHT = colors.HexColor("#cccccc")
C_WHITE = colors.white
C_GREEN = colors.HexColor("#00aa55")
C_RED   = colors.HexColor("#cc2244")
C_GOLD  = colors.HexColor("#cc9900")


def _styles():
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "rpt_title",
            fontName="Helvetica-Bold",
            fontSize=20,
            textColor=C_BLACK,
            spaceAfter=4,
            alignment=TA_CENTER,
        ),
        "subtitle": ParagraphStyle(
            "rpt_sub",
            fontName="Helvetica",
            fontSize=10,
            textColor=C_MID,
            spaceAfter=12,
            alignment=TA_CENTER,
        ),
        "section": ParagraphStyle(
            "rpt_section",
            fontName="Helvetica-Bold",
            fontSize=12,
            textColor=C_BLACK,
            spaceBefore=16,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "rpt_body",
            fontName="Helvetica",
            fontSize=9,
            textColor=C_BLACK,
            spaceAfter=3,
        ),
        "mono": ParagraphStyle(
            "rpt_mono",
            fontName="Courier",
            fontSize=9,
            textColor=C_BLACK,
        ),
        "bullet": ParagraphStyle(
            "rpt_bullet",
            fontName="Helvetica",
            fontSize=9,
            textColor=C_BLACK,
            leftIndent=12,
            spaceAfter=3,
        ),
    }
    return styles


def _fmt(v: float, prefix="R ") -> str:
    sign = "-" if v < 0 else ""
    return f"{sign}{prefix}{abs(v):,.2f}"


def generate_report(
    summary: dict,
    transactions: list[dict],
    insights: list[str],
    month: int,
    year: int,
    period_label: str = "",
) -> bytes:
    """
    Return PDF bytes for the given month/year report.

    summary keys: total_income, total_expenses, net_savings, savings_rate,
                  category_breakdown (list of {category_name, total, count})
    transactions: list of {date, description, amount, category_name}
    insights: list of insight strings
    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    s = _styles()
    month_name = datetime(year, month, 1).strftime("%B %Y")
    story = []

    # ── Title ────────────────────────────────────────────────────────────────
    story.append(Paragraph("Personal Finance Report", s["title"]))
    story.append(Paragraph(f"{month_name}{' · ' + period_label if period_label else ''}", s["subtitle"]))
    story.append(HRFlowable(width="100%", thickness=1.5, color=C_BLACK))
    story.append(Spacer(1, 12))

    # ── Summary cards ────────────────────────────────────────────────────────
    story.append(Paragraph("Monthly Summary", s["section"]))

    inc  = summary.get("total_income",   0.0)
    exp  = summary.get("total_expenses", 0.0)
    net  = summary.get("net_savings",    0.0)
    rate = summary.get("savings_rate",   0.0)

    summary_data = [
        ["Total Income", "Total Expenses", "Net Savings", "Savings Rate"],
        [
            Paragraph(f"<font color='#00aa55'><b>{_fmt(inc)}</b></font>", s["mono"]),
            Paragraph(f"<font color='#cc2244'><b>{_fmt(abs(exp))}</b></font>", s["mono"]),
            Paragraph(
                f"<font color='{'#00aa55' if net >= 0 else '#cc2244'}'><b>{_fmt(net)}</b></font>",
                s["mono"],
            ),
            Paragraph(f"<b>{rate:.1f}%</b>", s["mono"]),
        ],
    ]

    summary_tbl = Table(summary_data, colWidths=[1.6 * inch] * 4)
    summary_tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, 0), C_DARK),
        ("TEXTCOLOR",    (0, 0), (-1, 0), C_WHITE),
        ("FONTNAME",     (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",     (0, 0), (-1, 0), 9),
        ("ALIGN",        (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [C_LIGHT, C_WHITE]),
        ("GRID",         (0, 0), (-1, -1), 0.5, C_MID),
        ("TOPPADDING",   (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(summary_tbl)
    story.append(Spacer(1, 12))

    # ── Category breakdown ───────────────────────────────────────────────────
    breakdown = summary.get("category_breakdown", [])
    if breakdown:
        story.append(Paragraph("Expense Breakdown by Category", s["section"]))
        cat_data = [["Category", "Amount", "# Txns", "% of Exp."]]
        total_exp = abs(exp) or 1
        for item in sorted(breakdown, key=lambda x: abs(x.get("total", 0)), reverse=True):
            cat_data.append([
                item.get("category_name", "—"),
                _fmt(abs(item.get("total", 0))),
                str(item.get("count", 0)),
                f"{abs(item.get('total', 0)) / total_exp * 100:.1f}%",
            ])
        cat_tbl = Table(cat_data, colWidths=[2.8 * inch, 1.4 * inch, 0.8 * inch, 1.0 * inch])
        cat_tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0), C_DARK),
            ("TEXTCOLOR",     (0, 0), (-1, 0), C_WHITE),
            ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, -1), 8),
            ("ALIGN",         (1, 0), (-1, -1), "RIGHT"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f5f5")]),
            ("GRID",          (0, 0), (-1, -1), 0.3, C_LIGHT),
            ("TOPPADDING",    (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(cat_tbl)
        story.append(Spacer(1, 12))

    # ── Insights ─────────────────────────────────────────────────────────────
    if insights:
        story.append(Paragraph("Key Insights", s["section"]))
        for insight in insights:
            story.append(Paragraph(f"• {insight}", s["bullet"]))
        story.append(Spacer(1, 12))

    # ── Transaction detail ───────────────────────────────────────────────────
    if transactions:
        story.append(Paragraph("Transaction Detail", s["section"]))
        txn_data = [["Date", "Description", "Category", "Amount"]]
        for t in sorted(transactions, key=lambda x: x.get("date", "")):
            amt = t.get("amount", 0)
            color_tag = "#00aa55" if amt > 0 else "#cc2244"
            txn_data.append([
                str(t.get("date", "")),
                (t.get("description", ""))[:45],
                t.get("category_name", "—") or "—",
                Paragraph(
                    f"<font color='{color_tag}'>{_fmt(amt)}</font>",
                    s["mono"],
                ),
            ])

        # Limit to 200 rows for readability
        if len(txn_data) > 201:
            txn_data = txn_data[:201]
            txn_data.append(["…", "Table truncated to 200 rows", "", ""])

        txn_tbl = Table(
            txn_data,
            colWidths=[0.85 * inch, 3.0 * inch, 1.65 * inch, 1.0 * inch],
            repeatRows=1,
        )
        txn_tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0), C_DARK),
            ("TEXTCOLOR",     (0, 0), (-1, 0), C_WHITE),
            ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, -1), 7.5),
            ("ALIGN",         (3, 0), (3, -1), "RIGHT"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f5f5")]),
            ("GRID",          (0, 0), (-1, -1), 0.3, C_LIGHT),
            ("TOPPADDING",    (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(txn_tbl)

    # ── Footer note ──────────────────────────────────────────────────────────
    story.append(Spacer(1, 16))
    story.append(HRFlowable(width="100%", thickness=0.5, color=C_LIGHT))
    story.append(Paragraph(
        f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')} · Personal Finance Dashboard",
        ParagraphStyle("footer", fontName="Helvetica", fontSize=7, textColor=C_MID, alignment=TA_CENTER),
    ))

    doc.build(story)
    return buf.getvalue()
