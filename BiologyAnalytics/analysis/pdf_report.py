
import os
import tempfile
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image, PageBreak, KeepTogether
)


def _safe(v, digits=1):
    try:
        return f"{float(v):.{digits}f}"
    except Exception:
        return "—"


def create_student_report(student_name, details, output_path):
    """
    Create a professional PDF report for one student.
    The report contains:
      - Student summary and level
      - Attendance
      - Scores
      - Academy comparison
      - Performance-over-time chart
      - Lesson-performance chart
      - Attendance chart
      - Detailed records table
    """
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=14 * mm,
        leftMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"Biology Student Report - {student_name}",
        author="Biology Academy Analytics",
    )

    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=22,
        leading=26,
        alignment=TA_CENTER,
        spaceAfter=8,
    )
    subtitle = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#64748B"),
        alignment=TA_CENTER,
        spaceAfter=14,
    )
    section = ParagraphStyle(
        "Section",
        parent=styles["Heading2"],
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#1D4ED8"),
        spaceBefore=10,
        spaceAfter=8,
    )
    body = ParagraphStyle(
        "Body",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=14,
    )
    small = ParagraphStyle(
        "Small",
        parent=styles["BodyText"],
        fontSize=8,
        leading=10,
    )

    story = []

    story.append(Paragraph("Biology Academy — Student Performance Report", title))
    story.append(Paragraph(
        f"<b>{student_name}</b><br/>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        subtitle
    ))

    # Summary cards as a table
    summary_data = [
        ["Average Score", f"{_safe(details['average'])}%"],
        ["Level", str(details["level"])],
        ["Attendance", f"{_safe(details['attendance'])}%"],
        ["Rank", f"#{details['rank']} / {details['total_students']}"],
        ["Highest Score", f"{_safe(details['highest'])}%"],
        ["Lowest Score", f"{_safe(details['lowest'])}%"],
        ["Trend", str(details["trend"])],
        ["Lessons", str(details["lessons"])],
    ]

    summary_table = Table(
        summary_data,
        colWidths=[48 * mm, 42 * mm, 48 * mm, 42 * mm],
    )
    # Turn the 8 rows into 4 two-column cards per row.
    card_rows = []
    for i in range(0, len(summary_data), 2):
        a = summary_data[i]
        b = summary_data[i + 1]
        card_rows.append([a[0], a[1], b[0], b[1]])

    summary_table = Table(
        card_rows,
        colWidths=[37 * mm, 25 * mm, 37 * mm, 25 * mm],
        hAlign="CENTER",
    )
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(summary_table)

    story.append(Spacer(1, 8))
    story.append(Paragraph("Performance Assessment", section))

    difference = details["difference"]
    comparison = (
        f"The student's average score is <b>{_safe(details['average'])}%</b>, "
        f"which is <b>{'above' if difference >= 0 else 'below'}</b> the academy average "
        f"by <b>{abs(float(difference)):.1f} percentage points</b>."
    )
    story.append(Paragraph(comparison, body))

    strong = ", ".join(details["strong_lessons"]) or "No strong lessons identified"
    weak = ", ".join(details["weak_lessons"]) or "No weak lessons identified"

    story.append(Spacer(1, 5))
    story.append(Paragraph(f"<b>Strong lessons:</b> {strong}", body))
    story.append(Paragraph(f"<b>Lessons needing attention:</b> {weak}", body))

    # ---------------- Charts ----------------
    records = details["records"].copy()
    lesson_perf = details["lesson_performance"].copy()
    attendance = details["attendance_by_date"].copy()

    chart_files = []

    # Performance over time
    f1, ax1 = plt.subplots(figsize=(8.5, 3.0))
    f1.patch.set_facecolor("white")
    ax1.set_facecolor("white")
    if not records.empty:
        ax1.plot(
            records["Date"],
            records["Score Percentage"],
            marker="o",
            linewidth=2,
            label="Student Score",
        )
    ax1.axhline(
        float(details["academy_average"]),
        linestyle="--",
        linewidth=1.5,
        label="Academy Average",
    )
    ax1.set_ylim(0, 100)
    ax1.set_ylabel("Score %")
    ax1.set_title("Performance Over Time")
    ax1.grid(alpha=0.2)
    ax1.legend(fontsize=8)
    f1.autofmt_xdate()
    f1.tight_layout()
    p1 = os.path.join(tempfile.gettempdir(), f"bio_perf_{os.getpid()}.png")
    f1.savefig(p1, dpi=160, bbox_inches="tight")
    plt.close(f1)
    chart_files.append(p1)

    # Lesson performance
    f2, ax2 = plt.subplots(figsize=(8.5, 3.0))
    if not lesson_perf.empty:
        ax2.bar(
            lesson_perf.index.astype(str),
            lesson_perf.values,
        )
    ax2.axhline(80, linestyle="--", linewidth=1, label="Strong threshold")
    ax2.axhline(70, linestyle=":", linewidth=1, label="Needs attention")
    ax2.set_ylim(0, 100)
    ax2.set_ylabel("Average Score %")
    ax2.set_title("Performance by Lesson")
    ax2.tick_params(axis="x", rotation=45, labelsize=7)
    ax2.grid(axis="y", alpha=0.2)
    f2.tight_layout()
    p2 = os.path.join(tempfile.gettempdir(), f"bio_lessons_{os.getpid()}.png")
    f2.savefig(p2, dpi=160, bbox_inches="tight")
    plt.close(f2)
    chart_files.append(p2)

    # Attendance
    f3, ax3 = plt.subplots(figsize=(8.5, 2.8))
    if not attendance.empty:
        ax3.plot(
            attendance["Date"],
            attendance["Present"].astype(float) * 100,
            marker="o",
            linewidth=2,
        )
    ax3.set_ylim(0, 100)
    ax3.set_ylabel("Attendance %")
    ax3.set_title("Attendance History")
    ax3.grid(alpha=0.2)
    f3.autofmt_xdate()
    f3.tight_layout()
    p3 = os.path.join(tempfile.gettempdir(), f"bio_att_{os.getpid()}.png")
    f3.savefig(p3, dpi=160, bbox_inches="tight")
    plt.close(f3)
    chart_files.append(p3)

    story.append(Spacer(1, 10))
    story.append(Paragraph("Visual Analysis", section))

    for p in chart_files:
        story.append(Image(p, width=178 * mm, height=63 * mm))
        story.append(Spacer(1, 5))

    # ---------------- Detailed records ----------------
    story.append(PageBreak())
    story.append(Paragraph("Detailed Student Records", section))

    table_data = [[
        "Date", "Lesson", "Attendance", "Score", "Max", "Percentage"
    ]]

    for _, row in records.iterrows():
        date_value = row["Date"]
        if hasattr(date_value, "strftime"):
            date_value = date_value.strftime("%Y-%m-%d")
        else:
            date_value = str(date_value)

        table_data.append([
            date_value,
            str(row["Lesson Name"]),
            str(row["Attendance"]),
            _safe(row["Score"], 0),
            _safe(row["Max Score"], 0),
            f"{_safe(row['Score Percentage'])}%",
        ])

    # Limit width while preserving all records; ReportLab will split rows across pages.
    record_table = Table(
        table_data,
        repeatRows=1,
        colWidths=[25 * mm, 64 * mm, 28 * mm, 20 * mm, 20 * mm, 28 * mm],
    )
    record_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1D4ED8")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white, colors.HexColor("#F8FAFC")
        ]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(record_table)

    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "This report is automatically generated from the current Excel data in Biology Academy Analytics.",
        small
    ))

    doc.build(story)

    for p in chart_files:
        try:
            os.remove(p)
        except OSError:
            pass

    return output_path
