from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class FoodLogBase(BaseModel):
    food_name: str
    calories: float
    protein: float
    carbs: float
    fat: float

class FoodLogCreate(FoodLogBase):
    pass

class FoodLogResponse(FoodLogBase):
    id: int
    date: datetime

    class Config:
        orm_mode = True

class UserCreate(BaseModel):
    name: str
    email: str
    password: str
