import csv
import io
import os
from typing import List, Dict
from datetime import datetime
from . import crud
from sqlalchemy.orm import Session


def export_posts_csv(posts: List[Dict]) -> str:
    output = io.StringIO()
    if not posts:
        return output.getvalue()

    fieldnames = [
        "fb_post_id", "page_name", "message", "created_time",
        "like_count", "share_count", "comment_count", "reaction_count",
        "sentiment", "language", "post_url"
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for p in posts:
        writer.writerow({k: p.get(k, "") for k in fieldnames})
    return output.getvalue()


def export_posts_xlsx(posts: List[Dict]) -> bytes:
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "FB Posts"
    headers = [
        "FB Post ID", "Page Name", "Message", "Created Time",
        "Likes", "Shares", "Comments", "Reactions",
        "Sentiment", "Language", "Post URL"
    ]
    ws.append(headers)
    for p in posts:
        ws.append([
            p.get("fb_post_id", ""),
            p.get("page_name", ""),
            p.get("message", ""),
            str(p.get("created_time", "")),
            p.get("like_count", 0),
            p.get("share_count", 0),
            p.get("comment_count", 0),
            p.get("reaction_count", 0),
            p.get("sentiment", ""),
            p.get("language", ""),
            p.get("post_url", ""),
        ])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.read()


def export_posts_pdf(posts: List[Dict], title: str = "Facebook Posts Report") -> bytes:
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.units import inch

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(letter),
        rightMargin=0.5 * inch,
        leftMargin=0.5 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
        title=title,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontSize=18,
        textColor=colors.HexColor("#1877F2"),
        spaceAfter=12,
    )
    subtitle_style = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#666666"),
        spaceAfter=6,
    )

    elements = []
    elements.append(Paragraph(title, title_style))
    elements.append(
        Paragraph(
            f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')} | Total posts: {len(posts)}",
            subtitle_style,
        )
    )
    elements.append(Spacer(1, 12))

    if not posts:
        elements.append(Paragraph("No posts found.", styles["Normal"]))
    else:
        data = [
            [
                "Post ID",
                "Page",
                "Message",
                "Created",
                "Likes",
                "Shares",
                "Comments",
                "Sentiment",
                "URL",
            ]
        ]
        for p in posts:
            msg = (p.get("message") or "")[:80]
            if len(p.get("message") or "") > 80:
                msg += "..."
            data.append([
                p.get("fb_post_id", ""),
                p.get("page_name", ""),
                msg,
                str(p.get("created_time", ""))[:16],
                str(p.get("like_count", 0)),
                str(p.get("share_count", 0)),
                str(p.get("comment_count", 0)),
                p.get("sentiment", ""),
                p.get("post_url", "")[:50],
            ])

        col_widths = [0.8 * inch, 1.1 * inch, 2.6 * inch, 0.9 * inch,
                      0.5 * inch, 0.5 * inch, 0.6 * inch, 0.7 * inch, 1.2 * inch]
        table = Table(data, colWidths=col_widths, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1877F2")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#f0f2f5")]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (4, 0), (6, -1), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        elements.append(table)

    doc.build(elements)
    buf.seek(0)
    return buf.read()