import pandas as pd
import matplotlib
matplotlib.use('Agg')  # ✅ Prevent Tkinter "main thread" error
import matplotlib.pyplot as plt
import os
from datetime import datetime

TRACKER_FILE = "daily_nutrition_log.csv"
CHART_DIR = os.path.join("static", "charts")
os.makedirs(CHART_DIR, exist_ok=True)

# ------------------- Log daily food intake -------------------
def log_daily_intake(food_name: str, calories: float, protein: float, carbs: float, fat: float):
    """
    Store the food item and its nutrition into a daily log CSV file.
    """
    entry = {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "food": food_name,
        "calories": calories,
        "protein": protein,
        "carbs": carbs,
        "fat": fat
    }

    # Append entry to CSV file
    if os.path.exists(TRACKER_FILE):
        df = pd.read_csv(TRACKER_FILE)
        df = pd.concat([df, pd.DataFrame([entry])], ignore_index=True)
    else:
        df = pd.DataFrame([entry])
    df.to_csv(TRACKER_FILE, index=False)

    return f"✅ Logged {food_name} for {entry['date']}"

# ------------------- Generate Weekly Calorie Chart -------------------
def generate_weekly_chart(df=None):
    """
    Generate a chart showing daily total calorie intake over the week.
    Works with database DataFrame or CSV file.
    """
    # If no data passed, read from CSV file
    if df is None:
        if not os.path.exists(TRACKER_FILE):
            return None  # No data
        df = pd.read_csv(TRACKER_FILE)

    if df.empty:
        return None

    # Summarize total calories by date
    daily_summary = df.groupby("date")["calories"].sum().reset_index()

    plt.figure(figsize=(7, 4))
    plt.plot(daily_summary["date"], daily_summary["calories"], marker='o', color='orange')
    plt.title("Weekly Calorie Intake")
    plt.xlabel("Date")
    plt.ylabel("Total Calories")
    plt.xticks(rotation=45)
    plt.grid(True)
    plt.tight_layout()

    chart_path = os.path.join(CHART_DIR, "weekly_calorie_chart.png")
    plt.savefig(chart_path)
    plt.close()

    return chart_path

