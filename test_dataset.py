import pandas as pd

# Load dataset
df = pd.read_csv("nutrition.csv")

# Show first rows
print(df.head())

# Search for a food item
food_item = "apple"
food_data = df[df["food"].str.lower() == food_item.lower()]

if not food_data.empty:
    print("Nutrition Info for", food_item)
    print(food_data.to_dict(orient="records")[0])
else:
    print("Food not found!")
