import os
import customtkinter as ctk
from tkinter import filedialog, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from analysis.pdf_report import create_student_report
from analysis.student_analyzer import (
    get_student_summary,
    get_student_details,
    get_lesson_performance,
)


class Dashboard(ctk.CTkScrollableFrame):
    def __init__(self, parent, df, refresh_callback=None):
        super().__init__(
            parent,
            fg_color="transparent",
            scrollbar_button_color="#2563EB",
            scrollbar_button_hover_color="#60A5FA",
        )
        self.df = df.copy()
        self.filtered_df = self.df.copy()
        self.refresh_callback = refresh_callback
        self.selected_student = "All Students"
        self.selected_lesson = "All Lessons"
        self.student_search = ""
        self.student_results_popup = None
        self.student_result_widgets = []
        self.chart_refs = []
        self.build()

    def build(self):
        self.clear_content()
        self.create_header()
        self.create_filters()
        self.create_kpis()
        self.create_detail_section()
        self.create_charts()

    def clear_content(self):
        for w in self.winfo_children():
            w.destroy()
        self.chart_refs.clear()

    def create_header(self):
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.pack(fill="x", padx=20, pady=(12, 5))

        ctk.CTkLabel(
            box,
            text="🧬 Biology Academy Analytics",
            font=ctk.CTkFont(size=30, weight="bold"),
        ).pack(side="left")

        ctk.CTkLabel(
            box,
            text="Detailed Student Performance",
            text_color="gray",
            font=ctk.CTkFont(size=14),
        ).pack(side="right", pady=8)

    def create_filters(self):
        box = ctk.CTkFrame(self, corner_radius=18)
        box.pack(fill="x", padx=20, pady=12)

        ctk.CTkLabel(
            box, text="Student", font=ctk.CTkFont(size=15, weight="bold")
        ).pack(side="left", padx=(20, 8), pady=18)

        all_students = sorted(
            self.df["Student Name"]
            .dropna()
            .astype(str)
            .str.strip()
            .loc[lambda s: s.ne("")]
            .unique()
            .tolist()
        )

        query = getattr(self, "student_search", "").strip().casefold()

        if query:
            filtered_students = [
                name for name in all_students
                if query in name.casefold()
            ]
        else:
            filtered_students = all_students

        students = ["All Students"] + filtered_students

        self.student_search_entry = ctk.CTkEntry(
            box,
            width=260,
            height=40,
            placeholder_text="🔎 Search student name..."
        )
        self.student_search_entry.pack(side="left", padx=(0, 8))
        self.student_search_entry.bind("<KeyRelease>", self.on_student_search)
        self.student_search_entry.bind("<FocusIn>", self.on_student_search)
        self.student_search_entry.bind("<Down>", self.focus_search_results)

        self.student_menu = ctk.CTkOptionMenu(
            box,
            values=students,
            width=260,
            height=40,
            command=self.on_student_change,
        )
        self.student_menu.set(self.selected_student)
        self.student_menu.pack(side="left", padx=8)

        ctk.CTkLabel(
            box, text="Lesson", font=ctk.CTkFont(size=15, weight="bold")
        ).pack(side="left", padx=(25, 8))

        lessons = ["All Lessons"] + sorted(
            self.df["Lesson Name"].dropna().astype(str).unique().tolist()
        )

        self.lesson_menu = ctk.CTkOptionMenu(
            box,
            values=lessons,
            width=260,
            height=40,
            command=self.on_lesson_change,
        )
        self.lesson_menu.set(self.selected_lesson)
        self.lesson_menu.pack(side="left", padx=8)

        ctk.CTkButton(
            box,
            text="↻ Reset Filters",
            width=140,
            height=40,
            command=self.reset_filters,
        ).pack(side="right", padx=20)

        ctk.CTkButton(
            box,
            text="🔄 Sync Excel",
            width=135,
            height=40,
            command=self.sync_excel,
        ).pack(side="right", padx=(5, 8))

        self.pdf_button = ctk.CTkButton(
            box,
            text="📄 Download Student PDF",
            width=190,
            height=40,
            command=self.export_student_pdf,
        )
        self.pdf_button.pack(side="right", padx=(8, 5))

        self.update_pdf_button()

    def on_student_change(self, value):
        self.selected_student = value
        if hasattr(self, "student_search_entry"):
            self.student_search_entry.delete(0, "end")
            if value != "All Students":
                self.student_search_entry.insert(0, value)
        self.close_student_results()
        self.refresh_analysis()

    def on_lesson_change(self, value):
        self.selected_lesson = value
        self.refresh_analysis()

    def reset_filters(self):
        self.close_student_results()
        self.student_search_entry.delete(0, "end")
        self.selected_student = "All Students"
        self.selected_lesson = "All Lessons"
        self.student_menu.set(self.selected_student)
        self.lesson_menu.set(self.selected_lesson)
        self.update_pdf_button()
        self.refresh_analysis()

    def update_pdf_button(self):
        if hasattr(self, "pdf_button"):
            if self.selected_student == "All Students":
                self.pdf_button.configure(
                    state="disabled",
                    text="📄 Select Student First"
                )
            else:
                self.pdf_button.configure(
                    state="normal",
                    text="📄 Download Student PDF"
                )

    def export_student_pdf(self):
        if self.selected_student == "All Students":
            messagebox.showwarning(
                "Select a Student",
                "Please select a specific student first."
            )
            return

        details = get_student_details(
            self.df,
            self.selected_student
        )

        if not details:
            messagebox.showerror(
                "PDF Error",
                "Could not find data for this student."
            )
            return

        safe_name = "".join(
            ch for ch in self.selected_student
            if ch.isalnum() or ch in " _-"
        ).strip() or "Student"

        path = filedialog.asksaveasfilename(
            title="Save Student PDF Report",
            defaultextension=".pdf",
            initialfile=f"{safe_name}_Biology_Report.pdf",
            filetypes=[("PDF files", "*.pdf")]
        )

        if not path:
            return

        try:
            create_student_report(
                self.selected_student,
                details,
                path
            )

            messagebox.showinfo(
                "PDF Ready",
                f"Student report saved successfully.\\n\\n{path}"
            )

        except Exception as e:
            messagebox.showerror(
                "PDF Error",
                f"Could not create the PDF report.\\n\\n{e}"
            )

    def sync_excel(self):
        if self.refresh_callback is not None:
            self.refresh_callback()
        else:
            messagebox.showwarning(
                "Refresh",
                "Excel refresh callback is not available."
            )

    def get_all_student_names(self):
        return sorted(
            self.df["Student Name"]
            .dropna()
            .astype(str)
            .str.strip()
            .loc[lambda s: s.ne("")]
            .unique()
            .tolist()
        )

    def on_student_search(self, event=None):
        if not hasattr(self, "student_search_entry"):
            return

        query = self.student_search_entry.get().strip().casefold()
        students = self.get_all_student_names()

        if query:
            matches = [
                name for name in students
                if query in name.casefold()
            ]
        else:
            matches = students

        self.show_student_results(matches)

    def show_student_results(self, matches):
        # Close the previous popup.
        self.close_student_results()

        if not hasattr(self, "student_search_entry"):
            return

        # Do not show a huge list while the user has not typed anything.
        # Show the first 12 students as a useful dropdown.
        display_matches = matches[:12]

        if not display_matches:
            popup = ctk.CTkToplevel(self.winfo_toplevel())
            popup.overrideredirect(True)
            popup.attributes("-topmost", True)

            x = self.student_search_entry.winfo_rootx()
            y = self.student_search_entry.winfo_rooty() + self.student_search_entry.winfo_height()

            popup.geometry(f"260x48+{x}+{y}")
            popup.configure(fg_color=("white", "#1F2937"))

            label = ctk.CTkLabel(
                popup,
                text="No students found",
                text_color=("gray40", "gray70"),
                anchor="w"
            )
            label.pack(fill="both", padx=12, pady=8)

            self.student_results_popup = popup
            self.student_result_widgets = []
            return

        height = min(48 * len(display_matches), 48 * 12)

        popup = ctk.CTkToplevel(self.winfo_toplevel())
        popup.overrideredirect(True)
        popup.attributes("-topmost", True)

        x = self.student_search_entry.winfo_rootx()
        y = self.student_search_entry.winfo_rooty() + self.student_search_entry.winfo_height()

        popup.geometry(f"260x{height}+{x}+{y}")

        frame = ctk.CTkFrame(
            popup,
            corner_radius=10,
            border_width=1,
            border_color=("gray80", "#374151")
        )
        frame.pack(fill="both", expand=True)

        self.student_results_popup = popup
        self.student_result_widgets = []

        for name in display_matches:
            button = ctk.CTkButton(
                frame,
                text=name,
                height=42,
                corner_radius=6,
                anchor="w",
                fg_color="transparent",
                hover_color=("gray90", "#374151"),
                text_color=("gray15", "white"),
                command=lambda n=name: self.select_student_from_search(n)
            )
            button.pack(fill="x", padx=4, pady=2)
            self.student_result_widgets.append(button)

        popup.bind("<FocusOut>", self.close_student_results)
        popup.bind("<Escape>", lambda e: self.close_student_results())

    def select_student_from_search(self, student_name):
        self.selected_student = student_name

        self.student_search_entry.delete(0, "end")
        self.student_search_entry.insert(0, student_name)

        self.close_student_results()

        if hasattr(self, "student_menu"):
            self.student_menu.set(student_name)

        self.refresh_analysis()

    def close_student_results(self, event=None):
        popup = getattr(self, "student_results_popup", None)

        if popup is not None:
            try:
                popup.destroy()
            except Exception:
                pass

        self.student_results_popup = None
        self.student_result_widgets = []

    def focus_search_results(self, event=None):
        widgets = getattr(self, "student_result_widgets", [])

        if widgets:
            widgets[0].focus_set()

        return "break"

    def get_filtered_data(self):
        data = self.df.copy()

        if self.selected_student != "All Students":
            data = data[data["Student Name"].eq(self.selected_student)]

        if self.selected_lesson != "All Lessons":
            data = data[data["Lesson Name"].eq(self.selected_lesson)]

        return data

    def refresh_analysis(self):
        students = set(
            self.df["Student Name"]
            .dropna()
            .astype(str)
            .str.strip()
        )
        lessons = set(
            self.df["Lesson Name"]
            .dropna()
            .astype(str)
            .str.strip()
        )

        if self.selected_student != "All Students":
            if self.selected_student.strip() not in students:
                self.selected_student = "All Students"

        if self.selected_lesson != "All Lessons":
            if self.selected_lesson.strip() not in lessons:
                self.selected_lesson = "All Lessons"

        self.filtered_df = self.get_filtered_data()
        self.build()

        self.student_menu.set(self.selected_student)
        self.lesson_menu.set(self.selected_lesson)
        self.update_pdf_button()

    def create_kpis(self):
        data = self.filtered_df
        summary = get_student_summary(self.df)

        if self.selected_student != "All Students":
            details = get_student_details(self.df, self.selected_student)
            if details:
                values = [
                    ("📊", "Average Score", f"{details['average']:.1f}%"),
                    ("🎯", "Level", details["level"]),
                    ("✅", "Attendance", f"{details['attendance']:.1f}%"),
                    ("🏆", "Rank", f"#{details['rank']} / {details['total_students']}"),
                ]
            else:
                values = [("📊", "Average Score", "—")]
        else:
            avg = data["Score Percentage"].mean() if not data.empty else 0
            attendance = (
                data["Attendance"].astype(str).str.lower().isin(
                    ["present", "p", "yes", "y", "1", "true", "حاضر", "حضور"]
                ).mean() * 100
                if not data.empty else 0
            )
            values = [
                ("👨‍🎓", "Students", str(summary["Student Name"].nunique())),
                ("📊", "Average Score", f"{avg:.1f}%"),
                ("✅", "Attendance", f"{attendance:.1f}%"),
                ("🏆", "Top Student", summary.iloc[0]["Student Name"] if not summary.empty else "—"),
            ]

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=8)

        for icon, title, value in values:
            self.kpi_card(row, icon, title, value)

    def kpi_card(self, parent, icon, title, value):
        card = ctk.CTkFrame(parent, corner_radius=18)
        card.pack(side="left", fill="both", expand=True, padx=5)

        ctk.CTkLabel(
            card, text=f"{icon}  {title}", text_color="gray",
            font=ctk.CTkFont(size=14)
        ).pack(pady=(18, 5))

        ctk.CTkLabel(
            card, text=value,
            font=ctk.CTkFont(size=23, weight="bold")
        ).pack(pady=(0, 18))

    def create_detail_section(self):
        if self.selected_student == "All Students":
            return

        details = get_student_details(self.df, self.selected_student)
        if not details:
            return

        box = ctk.CTkFrame(self, corner_radius=18)
        box.pack(fill="x", padx=20, pady=12)

        ctk.CTkLabel(
            box,
            text=f"🔎 Detailed Analysis — {self.selected_student}",
            font=ctk.CTkFont(size=21, weight="bold"),
        ).pack(anchor="w", padx=20, pady=(18, 10))

        info = ctk.CTkFrame(box, fg_color="transparent")
        info.pack(fill="x", padx=20, pady=(0, 15))

        items = [
            ("Level", details["level"]),
            ("Trend", details["trend"]),
            ("Highest", f"{details['highest']:.1f}%"),
            ("Lowest", f"{details['lowest']:.1f}%"),
            ("Academy Avg", f"{details['academy_average']:.1f}%"),
            ("Difference", f"{details['difference']:+.1f}%"),
            ("Present", str(details["present_count"])),
            ("Absent", str(details["absent_count"])),
        ]

        for title, value in items:
            card = ctk.CTkFrame(info, corner_radius=12)
            card.pack(side="left", fill="both", expand=True, padx=3)
            ctk.CTkLabel(card, text=title, text_color="gray").pack(pady=(10, 2))
            ctk.CTkLabel(
                card, text=value,
                font=ctk.CTkFont(size=15, weight="bold")
            ).pack(pady=(0, 10))

        strengths = ", ".join(details["strong_lessons"]) or "No strong lessons yet"
        weaknesses = ", ".join(details["weak_lessons"]) or "No weak lessons"

        ctk.CTkLabel(
            box,
            text=f"🟢 Strong Lessons: {strengths}",
            anchor="w",
            wraplength=1100,
        ).pack(fill="x", padx=20, pady=3)

        ctk.CTkLabel(
            box,
            text=f"🔴 Weak Lessons: {weaknesses}",
            anchor="w",
            wraplength=1100,
        ).pack(fill="x", padx=20, pady=(3, 18))

    def create_charts(self):
        if self.selected_student != "All Students":
            self.student_charts()
        else:
            self.overview_charts()

    def add_chart(self, title, fig):
        """
        Force the complete Matplotlib chart theme.
        This fixes black titles/labels appearing on dark mode.
        """
        mode = str(ctk.get_appearance_mode()).lower()

        if mode == "dark":
            bg = "#111827"
            fg = "#F9FAFB"
            grid = "#4B5563"
        else:
            bg = "#FFFFFF"
            fg = "#111827"
            grid = "#D1D5DB"

        # Figure background
        fig.patch.set_facecolor(bg)
        fig.patch.set_alpha(1.0)

        # Every axes + every text object
        for ax in fig.axes:
            ax.set_facecolor(bg)

            # Axis labels and title
            ax.title.set_color(fg)
            ax.xaxis.label.set_color(fg)
            ax.yaxis.label.set_color(fg)

            # Tick labels
            ax.tick_params(
                axis="both",
                which="both",
                colors=fg,
                labelcolor=fg
            )

            # Spines
            for spine in ax.spines.values():
                spine.set_color(grid)

            # Grid
            ax.grid(
                True,
                alpha=0.18,
                color=grid
            )

            # Legend
            legend = ax.get_legend()

            if legend is not None:
                legend.get_frame().set_facecolor(bg)
                legend.get_frame().set_edgecolor(grid)

                for text in legend.get_texts():
                    text.set_color(fg)

            # Text objects created by matplotlib
            for text in ax.texts:
                text.set_color(fg)

        fig.tight_layout()

        frame = ctk.CTkFrame(
            self,
            corner_radius=18
        )

        frame.pack(
            fill="x",
            padx=20,
            pady=10
        )

        ctk.CTkLabel(
            frame,
            text=title,
            font=ctk.CTkFont(
                size=20,
                weight="bold"
            )
        ).pack(
            anchor="w",
            padx=18,
            pady=(15, 5)
        )

        canvas = FigureCanvasTkAgg(
            fig,
            master=frame
        )

        canvas.draw()

        widget = canvas.get_tk_widget()

        # Match the chart canvas with the selected theme
        widget.configure(
            background=bg,
            highlightthickness=0
        )

        widget.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        self.chart_refs.append(canvas)

        plt.close(fig)

    def student_charts(self):
        details = get_student_details(self.df, self.selected_student)
        if not details:
            return

        data = details["records"].copy()

        # 1 - Performance over time
        fig, ax = plt.subplots(figsize=(12, 4))
        ax.plot(
            data["Date"],
            data["Score Percentage"],
            marker="o",
            linewidth=2,
        )
        ax.axhline(details["academy_average"], linestyle="--", linewidth=1.5, label="Academy Average")
        ax.set_ylim(0, 100)
        ax.set_ylabel("Score %")
        ax.set_title("Performance Over Time")
        ax.legend()
        self.add_chart("📈 Performance Over Time", fig)

        # 3 - Student vs academy average
        fig, ax = plt.subplots(figsize=(8, 4))
        labels = ["Student", "Academy"]
        values = [details["average"], details["academy_average"]]
        ax.bar(labels, values)
        ax.set_ylim(0, 100)
        ax.set_ylabel("Score %")
        ax.set_title("Student vs Academy Average")
        self.add_chart("🎯 Student vs Academy", fig)

        # 4 - Score distribution
        fig, ax = plt.subplots(figsize=(10, 4))
        scores = data["Score Percentage"].dropna()
        ax.hist(scores, bins=8)
        ax.set_xlim(0, 100)
        ax.set_xlabel("Score %")
        ax.set_ylabel("Number of Records")
        ax.set_title("Score Distribution")
        self.add_chart("📊 Score Distribution", fig)

        # 5 - Attendance history
        attendance = details["attendance_by_date"].copy()
        fig, ax = plt.subplots(figsize=(12, 4))
        if not attendance.empty:
            ax.plot(
                attendance["Date"],
                attendance["Present"] * 100,
                marker="o",
                linewidth=2,
            )
        ax.set_ylim(0, 100)
        ax.set_ylabel("Attendance %")
        ax.set_title("Attendance History")
        self.add_chart("📅 Attendance History", fig)

        # 6 - Strong vs weak lessons
        lesson_perf = details["lesson_performance"]
        fig, ax = plt.subplots(figsize=(12, 4))
        colors = [
            1 if value >= 80 else 0
            for value in lesson_perf.values
        ]
        ax.bar(lesson_perf.index.astype(str), lesson_perf.values)
        ax.axhline(80, linestyle="--", linewidth=1)
        ax.axhline(70, linestyle="--", linewidth=1)
        ax.set_ylim(0, 100)
        ax.set_ylabel("Average Score %")
        ax.set_title("Strong / Weak Lesson Thresholds")
        ax.tick_params(axis="x", rotation=45)
        self.add_chart("💪 Strong vs Weak Lessons", fig)

        self.create_records_table(data)

    def overview_charts(self):
        data = self.filtered_df
        if data.empty:
            return

        # Overview 1 - lesson performance
        lessons = get_lesson_performance(data)
        fig, ax = plt.subplots(figsize=(12, 4))
        ax.bar(lessons["Lesson Name"].astype(str), lessons["Average Score"])
        ax.set_ylim(0, 100)
        ax.set_ylabel("Average Score %")
        ax.set_title("Average Performance by Biology Lesson")
        ax.tick_params(axis="x", rotation=45)
        self.add_chart("📚 Academy Lesson Performance", fig)

        # Overview 2 - score distribution
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.hist(data["Score Percentage"].dropna(), bins=10)
        ax.set_xlim(0, 100)
        ax.set_xlabel("Score %")
        ax.set_ylabel("Records")
        ax.set_title("Academy Score Distribution")
        self.add_chart("📊 Academy Score Distribution", fig)

        # Overview 3 - top students
        summary = get_student_summary(self.df).head(10)
        fig, ax = plt.subplots(figsize=(12, 4))
        ax.bar(summary["Student Name"].astype(str), summary["Average_Score"])
        ax.set_ylim(0, 100)
        ax.set_ylabel("Average Score %")
        ax.set_title("Top 10 Students")
        ax.tick_params(axis="x", rotation=45)
        self.add_chart("🏆 Top 10 Students", fig)

    def create_records_table(self, data):
        box = ctk.CTkFrame(self, corner_radius=18)
        box.pack(fill="x", padx=20, pady=12)

        ctk.CTkLabel(
            box, text="📋 Student Records",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(anchor="w", padx=18, pady=(15, 8))

        headers = [
            "Date", "Lesson Name", "Attendance",
            "Score", "Max Score", "Score Percentage"
        ]

        header_row = ctk.CTkFrame(box, fg_color="transparent")
        header_row.pack(fill="x", padx=15)

        for h in headers:
            ctk.CTkLabel(
                header_row, text=h,
                font=ctk.CTkFont(size=12, weight="bold")
            ).pack(side="left", fill="x", expand=True, padx=2, pady=5)

        for _, row in data.tail(100).iloc[::-1].iterrows():
            r = ctk.CTkFrame(box, fg_color="transparent")
            r.pack(fill="x", padx=15)

            values = [
                row["Date"].strftime("%Y-%m-%d") if pd_notna(row["Date"]) else "—",
                str(row["Lesson Name"]),
                str(row["Attendance"]),
                fmt(row["Score"]),
                fmt(row["Max Score"]),
                f"{row['Score Percentage']:.1f}%" if pd_notna(row["Score Percentage"]) else "—",
            ]

            for value in values:
                ctk.CTkLabel(
                    r, text=value,
                    font=ctk.CTkFont(size=11)
                ).pack(side="left", fill="x", expand=True, padx=2, pady=4)


def pd_notna(value):
    try:
        return value == value
    except Exception:
        return False


def fmt(value):
    return f"{value:.0f}" if pd_notna(value) else "—"
