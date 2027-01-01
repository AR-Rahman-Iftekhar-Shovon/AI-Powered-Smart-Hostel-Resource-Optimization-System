"""
Shared prediction code for the web app, the console menu and ml/predict.py.
"""
import json
import os
import pickle
from datetime import datetime, timedelta

import pandas as pd

MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'trained_model.pkl')
METRICS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'model_metrics.json')
MEAL_TYPES = ('Breakfast', 'Lunch', 'Dinner')
FEATURES = ['day_of_week', 'meal_type', 'is_weekend', 'is_holiday']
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


def load_metrics():
    """Load the measured results of the last training. Returns None if there are none."""
    if not os.path.exists(METRICS_PATH):
        return None
    with open(METRICS_PATH, encoding='utf-8') as f:
        return json.load(f)


def create_features(date_str, meal_type, holidays=()):
    """Build the model input for one meal on one date (YYYY-MM-DD)."""
    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
    return {
        'day_of_week': date_obj.strftime('%A'),
        'meal_type': meal_type,
        'is_weekend': int(is_weekend(date_obj)),
        'is_holiday': int(date_str in holidays),
    }


def predict_meal(model, date_str, meal_type, total_students, holidays=()):
    """
    Predict how many students will eat one meal.
    The model predicts the share of students who eat, so the result follows the
    current number of students and always stays between 0 and that number.
    """
    features = create_features(date_str, meal_type, holidays)
    rate = float(model.predict(pd.DataFrame([features])[FEATURES])[0])
    count = round(max(0.0, min(rate, 1.0)) * total_students)
    return {
        'date': date_str,
        'day': datetime.strptime(date_str, '%Y-%m-%d').strftime('%A'),
        'meal_type': meal_type,
        'is_weekend': features['is_weekend'],
        'is_holiday': features['is_holiday'],
        'prediction': count,
        'food_kg': round(count * FOOD_KG_PER_STUDENT, 2),
    }


def predict_next_days(model, meal_type, total_students, holidays=(), days=7):
    """Predict one meal for each of the next days, starting tomorrow."""
    today = datetime.now()
    return [
        predict_meal(model, (today + timedelta(days=i)).strftime('%Y-%m-%d'), meal_type, total_students, holidays)
        for i in range(1, days + 1)
    ]


def predict_tomorrow(model, total_students, holidays=()):
    """Predict every meal for tomorrow."""
    meals = [predict_next_days(model, meal, total_students, holidays, days=1)[0] for meal in MEAL_TYPES]
    return {
        'day': meals[0]['day'],
        'is_weekend': meals[0]['is_weekend'],
        'is_holiday': meals[0]['is_holiday'],
        'meals': meals,
        'total': sum(meal['prediction'] for meal in meals),
    }
