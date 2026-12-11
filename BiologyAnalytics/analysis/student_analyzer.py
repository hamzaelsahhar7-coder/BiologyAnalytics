import pandas as pd


def is_present(value):
    if pd.isna(value):
        return False

    value = str(value).strip().lower()

    return value in {
        "present", "p", "yes", "y", "1", "true", "حاضر", "حضور"
    }


def get_student_level(score):
    if pd.isna(score):
        return "No Data"
    if score >= 90:
        return "Excellent"
    if score >= 80:
        return "Very Good"
    if score >= 70:
        return "Good"
    if score >= 60:
        return "Needs Improvement"
    return "Needs Attention"


def get_trend_label(values):
    values = pd.Series(values).dropna().tolist()

    if len(values) < 3:
        return "Not Enough Data"

    half = len(values) // 2
    first = sum(values[:half]) / len(values[:half])
    second = sum(values[half:]) / len(values[half:])
    diff = second - first

    if diff >= 5:
        return "Improving"
    if diff <= -5:
        return "Declining"
    return "Stable"


def get_student_summary(df):
    if df is None or df.empty:
        return pd.DataFrame()

    data = df.copy()
    data["Score Percentage"] = pd.to_numeric(
        data["Score Percentage"], errors="coerce"
    )
    data["Present"] = data["Attendance"].apply(is_present)

    summary = (
        data.groupby("Student Name")
        .agg(
            Average_Score=("Score Percentage", "mean"),
            Lessons=("Lesson Name", "nunique"),
            Highest_Score=("Score Percentage", "max"),
            Lowest_Score=("Score Percentage", "min"),
            Attendance=("Present", "mean"),
        )
        .reset_index()
    )

    summary["Attendance"] *= 100
    summary["Level"] = summary["Average_Score"].apply(get_student_level)

    trends = []
    for student in summary["Student Name"]:
        values = data.loc[
            data["Student Name"].eq(student), "Score Percentage"
        ]
        trends.append(get_trend_label(values))

    summary["Trend"] = trends
    summary = summary.sort_values("Average_Score", ascending=False).reset_index(drop=True)
    summary.insert(0, "Rank", range(1, len(summary) + 1))
    return summary


def get_student_details(df, student_name):
    if df is None or df.empty or not student_name:
        return None

    data = df[df["Student Name"].astype(str).str.strip().eq(str(student_name).strip())].copy()
    if data.empty:
        return None

    data["Score Percentage"] = pd.to_numeric(data["Score Percentage"], errors="coerce")
    data["Present"] = data["Attendance"].apply(is_present)
    data = data.sort_values("Date")

    summary = get_student_summary(df)
    row = summary[summary["Student Name"].eq(student_name)]
    rank = int(row.iloc[0]["Rank"]) if not row.empty else None

    academy_average = pd.to_numeric(df["Score Percentage"], errors="coerce").mean()
    average = data["Score Percentage"].mean()

    lesson_performance = (
        data.groupby("Lesson Name")["Score Percentage"]
        .mean()
        .sort_values(ascending=False)
    )

    attendance_by_date = (
        data.groupby("Date")["Present"]
        .mean()
        .reset_index()
    )

    return {
        "average": average,
        "academy_average": academy_average,
        "difference": average - academy_average,
        "highest": data["Score Percentage"].max(),
        "lowest": data["Score Percentage"].min(),
        "lessons": data["Lesson Name"].nunique(),
        "attendance": data["Present"].mean() * 100,
        "present_count": int(data["Present"].sum()),
        "absent_count": int((~data["Present"]).sum()),
        "level": get_student_level(average),
        "trend": get_trend_label(data["Score Percentage"]),
        "rank": rank,
        "total_students": len(summary),
        "strong_lessons": lesson_performance[lesson_performance >= 80].head(5).index.tolist(),
        "weak_lessons": lesson_performance[lesson_performance < 70].sort_values().head(5).index.tolist(),
        "lesson_performance": lesson_performance,
        "attendance_by_date": attendance_by_date,
        "records": data,
    }


def get_lesson_performance(df):
    if df is None or df.empty:
        return pd.DataFrame()

    result = (
        df.groupby("Lesson Name")["Score Percentage"]
        .mean()
        .sort_values(ascending=False)
        .reset_index()
    )
    result.columns = ["Lesson Name", "Average Score"]
    return result
