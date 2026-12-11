import os
import pandas as pd

REQUIRED_COLUMNS = [
    "Student Name",
    "Date",
    "Lesson Name",
    "Attendance",
    "Score",
    "Max Score",
    "Score Percentage",
]


def load_excel(file_path):
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Excel file was not found:\n{file_path}")

    try:
        df = pd.read_excel(file_path)
    except Exception as e:
        raise ValueError(f"Could not read Excel file:\n{e}")

    df.columns = df.columns.astype(str).str.strip()

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            "Missing required columns:\n\n"
            + "\n".join(f"• {c}" for c in missing)
        )

    df = df[REQUIRED_COLUMNS].copy()

    df["Student Name"] = df["Student Name"].fillna("").astype(str).str.strip()
    df["Lesson Name"] = df["Lesson Name"].fillna("").astype(str).str.strip()
    df["Attendance"] = df["Attendance"].fillna("").astype(str).str.strip()

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Score"] = pd.to_numeric(df["Score"], errors="coerce")
    df["Max Score"] = pd.to_numeric(df["Max Score"], errors="coerce")
    df["Score Percentage"] = pd.to_numeric(df["Score Percentage"], errors="coerce")

    calculated = df["Score"].div(df["Max Score"]).mul(100)
    df["Score Percentage"] = df["Score Percentage"].fillna(calculated).clip(0, 100)

    df = df[df["Student Name"].ne("")].copy()
    return df


def is_present(value):
    if pd.isna(value):
        return False

    value = str(value).strip().lower()

    return value in {
        "present", "p", "yes", "y", "1", "true", "حاضر", "حضور"
    }
