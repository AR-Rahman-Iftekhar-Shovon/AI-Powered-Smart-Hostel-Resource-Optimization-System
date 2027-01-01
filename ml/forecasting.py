"""
Shared prediction code for the web app, the console menu and ml/predict.py.
"""
import os
import pickle
from datetime import datetime, timedelta

import pandas as pd

MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'trained_model.pkl')
MEAL_CODES = {'Breakfast': 0, 'Lunch': 1, 'Dinner': 2}
FOOD_KG_PER_STUDENT = 0.25
WEEKEND_DAYS = (4, 5)  # Friday and Saturday (0=Monday)


def is_weekend(date_obj):
    """True if the date falls on the hostel weekend."""
    return date_obj.weekday() in WEEKEND_DAYS


def load_model():
    """Load the trained model. Returns None if it has not been trained yet."""
    if not os.path.exists(MODEL_PATH):
        return None
    with open(MODEL_PATH, 'rb') as f:
        return pickle.load(f)


def create_features(date_str, meal_type):
    """Build the model input for one meal on one date (YYYY-MM-DD)."""
    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
    return {
        'day_of_week_num': date_obj.weekday(),  # 0=Monday, 6=Sunday
        'is_weekend': int(is_weekend(date_obj)),
        'month': date_obj.month,
        'day_of_month': date_obj.day,
        'meal_type_encoded': MEAL_CODES[meal_type],
    }


def predict_meal(model, date_str, meal_type, total_students):
    """
    Predict how many students will eat one meal.
    The result is always between 0 and the number of registered students.
    """
    features = create_features(date_str, meal_type)
    raw = model.predict(pd.DataFrame([features]))[0]
    count = max(0, min(round(float(raw)), total_students))
    return {
        'date': date_str,
        'day': datetime.strptime(date_str, '%Y-%m-%d').strftime('%A'),
        'meal_type': meal_type,
        'is_weekend': features['is_weekend'],
        'prediction': count,
        'food_kg': round(count * FOOD_KG_PER_STUDENT, 2),
    }


def predict_next_days(model, meal_type, total_students, days=7):
    """Predict one meal for each of the next days, starting tomorrow."""
    today = datetime.now()
    return [
        predict_meal(model, (today + timedelta(days=i)).strftime('%Y-%m-%d'), meal_type, total_students)
        for i in range(1, days + 1)
    ]
