import os
import sys

import pandas as pd

# Path setup
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from core.crud_operations import count_students, get_holidays
from core.menu_operations import food_needed, get_weekly_menu
from ml.forecasting import MEAL_TYPES, load_model, predict_next_days


def main():
    """Print the forecast for the next 7 days. Returns the exit code."""
    model = load_model()
    if model is None:
        print("\nModel not found! Run ml/train_model.py first.")
        return 1

    total_students = count_students()
    if total_students is None:
        print("\nCould not read the number of students from the database.")
        return 1

    holidays = get_holidays()
    forecasts = {meal: predict_next_days(model, meal, total_students, holidays) for meal in MEAL_TYPES}

    table = pd.DataFrame({
        'Date': [day['date'] for day in forecasts['Lunch']],
        'Day': [day['day'] for day in forecasts['Lunch']],
        'Type': ['Holiday' if day['is_holiday'] else 'Weekend' if day['is_weekend'] else 'Weekday'
                 for day in forecasts['Lunch']],
        **{meal: [day['prediction'] for day in days] for meal, days in forecasts.items()},
    })
    menu = get_weekly_menu()

    print("\n" + "=" * 60)
    print("     NEXT 7 DAYS FORECAST (students per meal)")
    print("=" * 60)
    print("\n" + table.to_string(index=False))
    print(f"\nRegistered students: {total_students}")
    if menu is None:
        print("The weekly menu could not be loaded, so there is no food list.")
        return 0
    print("\nFood for all these meals, before cooking:")
    for food in food_needed([day for days in forecasts.values() for day in days], menu):
        print(f"  {food['name']:<20} {food['quantity']:>8} {food['unit']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
