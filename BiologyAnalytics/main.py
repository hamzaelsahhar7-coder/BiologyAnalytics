import os
import json
import time
import customtkinter as ctk
from tkinter import filedialog, messagebox

from analysis.excel_loader import load_excel
from ui.dashboard import Dashboard

CONFIG_FILE = "config.json"


class BiologyAnalyticsApp(ctk.CTk):

    def __init__(self):
        self.config_data = self.load_config()
        self.appearance_mode = self.config_data.get("appearance_mode", "dark")

        ctk.set_appearance_mode(self.appearance_mode)
        ctk.set_default_color_theme("blue")

        super().__init__()

        self.title("Biology Academy Analytics")
        self.geometry("1450x900")
        self.minsize(1150, 720)

        self.df = None
        self.excel_path = self.config_data.get("excel_path")
        self.excel_mtime = None
        self.dashboard = None

        self.create_ui()

        if self.excel_path and os.path.isfile(self.excel_path):
            self.load_excel_now(initial=True)
        else:
            self.show_empty_state()

        # Polling is intentionally used instead of watchdog.
        # Excel may save by replacing/renaming the file, which can make
        # watchdog "modified" events unreliable.
        self.after(1500, self.check_excel_changes)

        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # ---------------- CONFIG ----------------

    def load_config(self):
        if not os.path.exists(CONFIG_FILE):
            return {}
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def save_config(self):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "excel_path": self.excel_path,
                    "appearance_mode": self.appearance_mode,
                },
                f,
                indent=4,
            )

    # ---------------- THEME ----------------

    def toggle_theme(self):
        self.appearance_mode = (
            "light" if self.appearance_mode == "dark" else "dark"
        )
        ctk.set_appearance_mode(self.appearance_mode)
        self.theme_button.configure(text=self.theme_button_text())
        self.save_config()

        if self.df is not None:
            self.show_dashboard()

    def theme_button_text(self):
        return "☀️  Light Mode" if self.appearance_mode == "dark" else "🌙  Dark Mode"

    # ---------------- UI ----------------

    def create_ui(self):
        self.sidebar = ctk.CTkFrame(self, width=240, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(
            self.sidebar, text="🧬", font=ctk.CTkFont(size=50)
        ).pack(pady=(30, 0))

        ctk.CTkLabel(
            self.sidebar,
            text="Biology\nAnalytics",
            font=ctk.CTkFont(size=26, weight="bold"),
        ).pack(pady=(0, 30))

        ctk.CTkButton(
            self.sidebar,
            text="📊  Dashboard",
            height=45,
            command=self.show_dashboard,
        ).pack(fill="x", padx=20, pady=7)

        ctk.CTkButton(
            self.sidebar,
            text="⬆  Upload File",
            height=45,
            command=self.upload_file,
        ).pack(fill="x", padx=20, pady=7)

        ctk.CTkButton(
            self.sidebar,
            text="🔄  Sync Excel Data",
            height=45,
            command=lambda: self.load_excel_now(initial=False),
        ).pack(fill="x", padx=20, pady=7)

        self.theme_button = ctk.CTkButton(
            self.sidebar,
            text=self.theme_button_text(),
            height=45,
            command=self.toggle_theme,
            font=ctk.CTkFont(size=15, weight="bold"),
        )
        self.theme_button.pack(fill="x", padx=20, pady=(20, 7))

        ctk.CTkButton(
            self.sidebar,
            text="📁  Show Excel Source",
            height=40,
            command=self.show_excel_source,
        ).pack(fill="x", padx=20, pady=7)

        self.file_status = ctk.CTkLabel(
            self.sidebar,
            text="No file loaded",
            text_color="gray",
            wraplength=195,
        )
        self.file_status.pack(side="bottom", padx=20, pady=25)

        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.pack(side="left", fill="both", expand=True)

        header = ctk.CTkFrame(self.main_frame, height=72, corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text="Student Performance Dashboard",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(side="left", padx=25)

        self.status_label = ctk.CTkLabel(header, text="Ready", text_color="gray")
        self.status_label.pack(side="right", padx=25)

        self.dashboard_container = ctk.CTkFrame(
            self.main_frame, fg_color="transparent"
        )
        self.dashboard_container.pack(fill="both", expand=True)

    # ---------------- EXCEL ----------------

    def upload_file(self):
        path = filedialog.askopenfilename(
            title="Select Biology Excel File",
            filetypes=[("Excel Files", "*.xlsx *.xls"), ("All Files", "*.*")],
        )
        if path:
            self.excel_path = os.path.abspath(path)
            self.save_config()
            self.load_excel_now(initial=False)

    def load_excel_now(self, initial=False):
        if not self.excel_path:
            if not initial:
                messagebox.showwarning("No File", "Please upload an Excel file first.")
            return

        path = os.path.abspath(self.excel_path)

        if not os.path.isfile(path):
            messagebox.showerror(
                "Excel File Not Found",
                f"The saved Excel file does not exist:\n\n{path}\n\n"
                "Use Upload File to select the current file."
            )
            return

        try:
            # Fresh read from the physical workbook on EVERY manual sync.
            fresh_df = load_excel(path)

            self.df = fresh_df.copy()

            try:
                self.excel_mtime = os.path.getmtime(path)
            except OSError:
                self.excel_mtime = None

            self.save_config()
            self.update_file_status()
            self.show_dashboard()

            self.status_label.configure(
                text=f"✓ Synced {len(self.df):,} rows • "
                     f"{self.df['Student Name'].nunique():,} students"
            )

        except PermissionError:
            messagebox.showwarning(
                "Excel File Is Busy",
                "Save the Excel file and close it, then press Sync Excel Data again.",
            )
        except Exception as e:
            if initial:
                self.show_empty_state()
            else:
                messagebox.showerror("Excel Error", str(e))

    def check_excel_changes(self):
        try:
            if self.excel_path and os.path.isfile(self.excel_path):
                current_mtime = os.path.getmtime(self.excel_path)

                if self.excel_mtime is None:
                    self.excel_mtime = current_mtime

                elif current_mtime != self.excel_mtime:
                    self.load_excel_now(initial=False)
                    self.status_label.configure(
                        text=f"🔄 Excel changed • "
                             f"{len(self.df):,} rows • Dashboard updated"
                    )
        except Exception:
            # Never stop the polling loop because Excel is temporarily busy.
            pass

        self.after(1500, self.check_excel_changes)

    def show_excel_source(self):
        if not self.excel_path:
            messagebox.showinfo("Excel Source", "No Excel file is currently loaded.")
            return

        exists = os.path.isfile(self.excel_path)

        if exists and self.df is not None:
            students = sorted(
                self.df["Student Name"].dropna().astype(str).str.strip().unique()
            )
            jana_matches = [
                s for s in students
                if s.casefold() == "jana mahmoud".casefold()
            ]
            msg = (
                f"Current Excel source:\n\n{self.excel_path}\n\n"
                f"Rows loaded: {len(self.df):,}\n"
                f"Unique students: {len(students):,}\n\n"
                f'Exact "Jana mahmoud" matches in CURRENT DATA: '
                f"{len(jana_matches)}"
            )
        else:
            msg = f"Saved Excel source:\n\n{self.excel_path}\n\nFile exists: {exists}"

        messagebox.showinfo("Excel Source / Sync Debug", msg)

    # ---------------- DASHBOARD ----------------

    def show_dashboard(self):
        if self.df is None:
            self.show_empty_state()
            return

        for widget in self.dashboard_container.winfo_children():
            widget.destroy()

        self.dashboard = Dashboard(
            self.dashboard_container,
            self.df,
            refresh_callback=lambda: self.load_excel_now(initial=False),
        )
        self.dashboard.pack(fill="both", expand=True)

    def show_empty_state(self):
        for widget in self.dashboard_container.winfo_children():
            widget.destroy()

        box = ctk.CTkFrame(self.dashboard_container, fg_color="transparent")
        box.pack(expand=True)

        ctk.CTkLabel(
            box, text="🧬", font=ctk.CTkFont(size=75)
        ).pack()

        ctk.CTkLabel(
            box,
            text="Biology Academy Analytics",
            font=ctk.CTkFont(size=30, weight="bold"),
        ).pack(pady=10)

        ctk.CTkLabel(
            box,
            text="Upload your Excel file to analyze student performance.",
            text_color="gray",
        ).pack()

        ctk.CTkButton(
            box,
            text="⬆  Upload Excel File",
            width=230,
            height=50,
            command=self.upload_file,
        ).pack(pady=25)

    # ---------------- STATUS / CLOSE ----------------

    def update_file_status(self):
        if self.excel_path:
            self.file_status.configure(
                text=(
                    f"📁 {os.path.basename(self.excel_path)}"
                    f"\n\n🔄 Auto Sync: ON"
                    f"\n📊 Rows: {len(self.df):,}"
                    f"\n👨‍🎓 Students: {self.df['Student Name'].nunique():,}"
                )
            )

    def on_close(self):
        self.save_config()
        self.destroy()


if __name__ == "__main__":
    app = BiologyAnalyticsApp()
    app.mainloop()
