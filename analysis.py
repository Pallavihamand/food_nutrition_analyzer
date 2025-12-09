import pandas as pd
import matplotlib.pyplot as plt
import os

# --- Load dataset ---
df = pd.read_csv("nutrition.csv")

# --- Find food item from dataset ---
def analyze_food(food_name: str):
    food = df[df["Food"].str.lower() == food_name.lower()]
    if food.empty:
        return None

    food_data = {
        "food": food_name,
        "calories": float(food["Calories"].values[0]),
        "protein": float(food["Protein"].values[0]),
        "carbs": float(food["Carbohydrates"].values[0]),
        "fat": float(food["Fat"].values[0])
    }

    return food_data


# --- Analyze nutrition healthiness ---
def analyze_nutrition(calories, protein, carbs, fat):
    analysis = {}

    # Calorie analysis
    if calories > 500:
        analysis["Calories"] = "High calorie — eat in moderation."
    elif calories < 150:
        analysis["Calories"] = "Low calorie — ideal for light meals."
    else:
        analysis["Calories"] = "Balanced calories — good energy source."

    # Protein analysis
    if protein < 3:
        analysis["Protein"] = "Low protein — add eggs, pulses, or yogurt."
    elif protein > 10:
        analysis["Protein"] = "High protein — great for muscle recovery."
    else:
        analysis["Protein"] = "Moderate protein level."

    # Carbohydrate analysis
    if carbs > 40:
        analysis["Carbs"] = "High carbs — limit for sugar control."
    elif carbs < 15:
        analysis["Carbs"] = "Low carbs — may need extra energy source."
    else:
        analysis["Carbs"] = "Good carb range."

    # Fat analysis
    if fat > 15:
        analysis["Fat"] = "High fat — avoid frequent consumption."
    else:
        analysis["Fat"] = "Healthy fat range."

    # Personalized suggestion
    if calories > 500:
        analysis["Suggestion"] = "Consider pairing with salad or fruit to balance nutrition."
    else:
        analysis["Suggestion"] = "Good food choice for daily diet."

    return analysis


# --- Generate a nutrition chart ---
def generate_nutrition_chart(food_name, calories, protein, carbs, fat):
    labels = ["Calories", "Protein", "Carbs", "Fat"]
    values = [calories, protein, carbs, fat]

    plt.figure(figsize=(5, 4))
    plt.bar(labels, values, color=["#ff9999", "#66b3ff", "#99ff99", "#ffcc99"])
    plt.title(f"Nutrition Breakdown: {food_name}")
    plt.xlabel("Nutrients")
    plt.ylabel("Value")

    # Save chart inside "charts" folder
    os.makedirs("charts", exist_ok=True)
    chart_path = os.path.join("charts", f"{food_name}_chart.png")
    plt.savefig(chart_path)
    plt.close()

    return chart_path

