
# visualization.py
import matplotlib.pyplot as plt
import os

CHART_DIR = os.path.join("static", "charts")
os.makedirs(CHART_DIR, exist_ok=True)

def generate_nutrition_chart(food_name: str, calories: float, protein: float, carbs: float, fat: float) -> str:
    """
    Generate a simple bar chart showing nutrient distribution.
    Returns the file path to the saved chart image.
    """

    # Data for chart
    nutrients = ["Calories", "Protein", "Carbs", "Fat"]
    values = [calories, protein, carbs, fat]

    # Plot chart
    plt.figure(figsize=(6, 4))
    plt.bar(nutrients, values, color=["orange", "green", "blue", "red"])
    plt.title(f"Nutrition Breakdown for {food_name.capitalize()}")
    plt.ylabel("Amount (g or kcal)")
    plt.tight_layout()

    # Save chart
    chart_path = os.path.join(CHART_DIR, f"{food_name.lower().replace(' ', '_')}_chart.png")
    plt.savefig(chart_path)
    plt.close()

    return chart_path
