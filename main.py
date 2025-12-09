from fastapi import FastAPI, Query, HTTPException, UploadFile, File, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from passlib.context import CryptContext
import pandas as pd
import shutil
import matplotlib.pyplot as plt
import os
import numpy as np
import requests
import sqlite3
from datetime import datetime
from rapidfuzz import process, fuzz
from tensorflow.keras.applications.resnet50 import ResNet50, preprocess_input, decode_predictions
from tensorflow.keras.preprocessing import image
from analysis import analyze_nutrition
from visualization import generate_nutrition_chart
from tracker import log_daily_intake

# -----------------------------------------------------------
# APP SETUP
# -----------------------------------------------------------
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)
app = FastAPI(title="Global Food Nutrition Analyzer 🌎🍎")
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

templates = Jinja2Templates(directory="templates")

# -----------------------------------------------------------
# DATABASE SETUP
# -----------------------------------------------------------
def get_connection():
    conn = sqlite3.connect("nutrition_analyzer.db", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

db = get_connection()
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT UNIQUE,
    password TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS user_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    food TEXT,
    calories REAL,
    protein REAL,
    carbs REAL,
    fat REAL,
    date TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")
db.commit()

# -----------------------------------------------------------
# DATASET
# -----------------------------------------------------------
OFF_CSV = "nutrition.csv"
if not os.path.exists(OFF_CSV):
    raise FileNotFoundError("nutrition.csv not found.")

df = pd.read_csv(OFF_CSV)
required_cols = ['food', 'calories', 'protein', 'carbs', 'fat']
if not all(col in df.columns for col in required_cols):
    raise ValueError("CSV missing required columns.")

df.dropna(subset=['food'], inplace=True)
for col in ['calories', 'protein', 'carbs', 'fat']:
    df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)

food_list = df["food"].str.lower().tolist()
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Load ResNet50 model
model = ResNet50(weights="imagenet")

USDA_API_KEY = "PrvKGOg4MllARIBnRWuFpcYoeTvLni2wgDNr6dpU"
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Simple user session (for demo)
current_user = {"id": None, "name": None, "email": None}

# -----------------------------------------------------------
# MODELS
# -----------------------------------------------------------
class NutritionResponse(BaseModel):
    food: str
    calories: float
    protein: float
    carbs: float
    fat: float

class UserRegister(BaseModel):
    name: str
    email: str
    password: str

class UserLogin(BaseModel):
    email: str
    password: str

# -----------------------------------------------------------
# HELPERS
# -----------------------------------------------------------
def predict_food(file_path: str) -> str:
    img = image.load_img(file_path, target_size=(224, 224))
    x = image.img_to_array(img)
    x = np.expand_dims(x, axis=0)
    x = preprocess_input(x)
    preds = model.predict(x)
    decoded = decode_predictions(preds, top=5)[0]
    predicted_labels = [label.replace("_", " ") for (_, label, _) in decoded]

    for lbl in predicted_labels:
        match = process.extractOne(lbl.lower(), food_list, scorer=fuzz.WRatio, score_cutoff=70)
        if match:
            return match[0]
    return predicted_labels[0]

def get_nutrition_from_usda(food_name: str):
    try:
        search_url = f"https://api.nal.usda.gov/fdc/v1/foods/search?query={food_name}&api_key={USDA_API_KEY}"
        res = requests.get(search_url).json()
        if not res.get("foods"):
            return None
        food_id = res["foods"][0]["fdcId"]
        detail_url = f"https://api.nal.usda.gov/fdc/v1/food/{food_id}?api_key={USDA_API_KEY}"
        detail_res = requests.get(detail_url).json()

        nutrients = {}
        for n in detail_res.get("foodNutrients", []):
            name = n.get("nutrientName") or n.get("nutrient", {}).get("name", "")
            value = n.get("value") or n.get("amount", 0)
            nutrients[name] = value

        return {
            "food": detail_res.get("description"),
            "calories": nutrients.get("Energy", 0),
            "protein": nutrients.get("Protein", 0),
            "carbs": nutrients.get("Carbohydrate, by difference", 0),
            "fat": nutrients.get("Total lipid (fat)", 0)
        }
    except Exception as e:
        print("USDA API error:", e)
        return None

def find_food_in_local(food_name: str):
    best_match = process.extractOne(food_name.lower(), food_list, scorer=fuzz.WRatio, score_cutoff=70)
    if best_match:
        matched_food = best_match[0]
        row = df[df["food"].str.lower() == matched_food].iloc[0]
        return NutritionResponse(
            food=row["food"],
            calories=float(row["calories"]),
            protein=float(row["protein"]),
            carbs=float(row["carbs"]),
            fat=float(row["fat"])
        )
    return None

# -----------------------------------------------------------
# AUTH ROUTES
# -----------------------------------------------------------
@app.post("/register")
def register_user(data: UserRegister):
    encoded_pw = data.password.encode("utf-8")[:72]
    safe_password = encoded_pw.decode("utf-8", errors="ignore")
    hashed_pw = pwd_context.hash(safe_password)
    try:
        cursor.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)", (data.name, data.email, hashed_pw))
        db.commit()
        return {"message": "✅ User registered successfully!"}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Email already registered.")

@app.post("/login")
def login_user(data: UserLogin):
    cursor.execute("SELECT id, name, password, email FROM users WHERE email = ?", (data.email,))
    user = cursor.fetchone()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    safe_pw = data.password.encode("utf-8")[:72].decode("utf-8", errors="ignore")
    if not pwd_context.verify(safe_pw, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    current_user.update({"id": user["id"], "name": user["name"], "email": user["email"]})
    return {"message": "✅ Login successful", "user_id": user["id"], "name": user["name"]}

@app.get("/logout")
def logout_user():
    current_user.update({"id": None, "name": None, "email": None})
    return RedirectResponse("/", status_code=302)

# -----------------------------------------------------------
# NUTRITION LOGGING
# -----------------------------------------------------------
@app.get("/nutrition/{food_name}")
def get_nutrition(food_name: str):
    local = find_food_in_local(food_name)
    if not local:
        local = get_nutrition_from_usda(food_name)
    if not local:
        raise HTTPException(status_code=404, detail="Food not found")

    nutrition = local.dict() if isinstance(local, NutritionResponse) else local

    log_daily_intake(
        nutrition["food"],
        nutrition["calories"],
        nutrition["protein"],
        nutrition["carbs"],
        nutrition["fat"]
    )

    if current_user["id"]:
        cursor.execute("""
            INSERT INTO user_logs (user_id, food, calories, protein, carbs, fat, date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            current_user["id"],
            nutrition["food"],
            nutrition["calories"],
            nutrition["protein"],
            nutrition["carbs"],
            nutrition["fat"],
            datetime.now().strftime("%Y-%m-%d")
        ))
        db.commit()

    chart_path = generate_nutrition_chart(
        food_name,
        nutrition["calories"],
        nutrition["protein"],
        nutrition["carbs"],
        nutrition["fat"]
    )

    suggestion = analyze_nutrition(
        nutrition["calories"],
        nutrition["protein"],
        nutrition["carbs"],
        nutrition["fat"]
    )

    return {
        "food": nutrition["food"],
        "calories": nutrition["calories"],
        "protein": nutrition["protein"],
        "carbs": nutrition["carbs"],
        "fat": nutrition["fat"],
        "chart_path": chart_path,
        "suggestion": suggestion
    }
# -----------------------------------------------------------
# IMAGE UPLOAD ROUTE
# -----------------------------------------------------------
@app.post("/upload/")
async def upload_file(file: UploadFile = File(...)):
    try:
        upload_path = os.path.join(UPLOAD_DIR, file.filename)
        with open(upload_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Predict food using ResNet model
        predicted_food = predict_food(upload_path)
        nutrition = find_food_in_local(predicted_food) or get_nutrition_from_usda(predicted_food)
        if not nutrition:
            raise HTTPException(status_code=404, detail="Food not found in dataset or USDA API")

        # Convert to dict if needed
        nutrition_data = nutrition.dict() if isinstance(nutrition, BaseModel) else nutrition

        # Generate chart and suggestion (same as /nutrition route)
        chart_path = generate_nutrition_chart(
            predicted_food,
            nutrition_data["calories"],
            nutrition_data["protein"],
            nutrition_data["carbs"],
            nutrition_data["fat"]
        )

        suggestion = analyze_nutrition(
            nutrition_data["calories"],
            nutrition_data["protein"],
            nutrition_data["carbs"],
            nutrition_data["fat"]
        )

        # Log intake
        log_daily_intake(
            nutrition_data["food"],
            nutrition_data["calories"],
            nutrition_data["protein"],
            nutrition_data["carbs"],
            nutrition_data["fat"]
        )

        # Save to DB if logged in
        if current_user["id"]:
            cursor.execute("""
                INSERT INTO user_logs (user_id, food, calories, protein, carbs, fat, date)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                current_user["id"],
                nutrition_data["food"],
                nutrition_data["calories"],
                nutrition_data["protein"],
                nutrition_data["carbs"],
                nutrition_data["fat"],
                datetime.now().strftime("%Y-%m-%d")
            ))
            db.commit()

        return {
            "message": f"✅ File '{file.filename}' uploaded successfully!",
            "predicted_food": predicted_food,
            "nutrition": nutrition_data,
            "chart_path": chart_path,
            "suggestion": suggestion,
            "file_url": f"/{UPLOAD_DIR}/{file.filename}"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# -----------------------------------------------------------
# WEEKLY REPORT (USER SPECIFIC)
# -----------------------------------------------------------
def generate_weekly_chart(df, user_id):
    df = df.sort_values("date")
    df_grouped = df.groupby("date")[["calories", "protein", "carbs", "fat"]].sum().reset_index()

    x = np.arange(len(df_grouped["date"]))
    width = 0.2
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(x - 1.5 * width, df_grouped["calories"], width, label="Calories", color="orange")
    ax.bar(x - 0.5 * width, df_grouped["protein"], width, label="Protein", color="green")
    ax.bar(x + 0.5 * width, df_grouped["carbs"], width, label="Carbs", color="blue")
    ax.bar(x + 1.5 * width, df_grouped["fat"], width, label="Fat", color="red")

    ax.set_xlabel("Date")
    ax.set_ylabel("Amount (g or kcal)")
    ax.set_title(f"Weekly Nutrition Report - {current_user['name']}")
    ax.set_xticks(x)
    ax.set_xticklabels(df_grouped["date"], rotation=45)
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.7)

    os.makedirs("static/reports", exist_ok=True)
    img_path = f"static/reports/weekly_user_{user_id}.png"
    plt.tight_layout()
    plt.savefig(img_path)
    plt.close(fig)

    return img_path


@app.get("/weekly-report/{user_id}")
def get_user_weekly_report(user_id: int):
    cursor.execute("""
    SELECT date, calories, protein, carbs, fat
    FROM user_logs
    WHERE user_id = ?
      AND date >= DATE('now', '-7 days')
    ORDER BY date ASC
""", (user_id,))

    data = cursor.fetchall()

    if not data:
        raise HTTPException(status_code=404, detail="No records found for this user.")

    df_weekly = pd.DataFrame(data, columns=["date", "calories", "protein", "carbs", "fat"])
    chart_path = generate_weekly_chart(df_weekly, user_id)

    return {
        "message": f"📊 Weekly report for {current_user['name']} generated successfully",
        "chart_path": chart_path
    }

# -----------------------------------------------------------
# FRONTEND ROUTES
# -----------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    if not current_user["id"]:
        return RedirectResponse("/", status_code=302)
    return templates.TemplateResponse("dashboard.html", {"request": request, "user": current_user})

@app.get("/report", response_class=HTMLResponse)
def report(request: Request):
    if not current_user["id"]:
        return RedirectResponse("/", status_code=302)

    user_id = current_user["id"]
    chart_data = get_user_weekly_report(user_id)

    return templates.TemplateResponse("report.html", {
        "request": request,
        "user": current_user,
        "chart_path": chart_data["chart_path"],
        "message": chart_data["message"]
    })

# -----------------------------------------------------------
# RUN
# -----------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)


