"""Training from the database, and saved predictions."""
import os
import pickle
from datetime import date, timedelta

import pytest

from conftest import TODAY
from core.crud_operations import save_meal_attendance, save_predictions
from core.data_to_pandas import ExportError
from ml.forecasting import MEAL_TYPES, MODEL_PATH, is_weekend, predict_meal
from ml.pipeline import retrain


def add_attendance(database, days):
    """10 students. Eight eat on a working day and four at the weekend."""
    database.executemany("INSERT INTO students (Student_ID, Name, Join_Date) VALUES (%s, 'Student', '2020-01-01')",
                         [(i,) for i in range(4, 11)])
    rows = []
    for i in range(1, days + 1):
        day = date.today() - timedelta(days=i)
        eaters = 4 if is_weekend(day) else 8
        rows += [(student, day, meal, int(student <= eaters)) for meal in MEAL_TYPES for student in range(1, 11)]
    database.executemany('INSERT INTO daily_attendance (Student_ID, Date, Meal_Type, Is_Present) '
                         'VALUES (%s, %s, %s, %s)', rows)


def test_model_learns_the_pattern_in_the_database(db, database, safe_files):
    add_attendance(database, 60)
    metrics = retrain()
    assert metrics['test_mae'] < 1 < metrics['baseline_mae']

    with open(safe_files / 'model.pkl', 'rb') as file:
        model = pickle.load(file)
    assert predict_meal(model, '2027-01-03', 'Lunch', 100)['prediction'] == pytest.approx(80, abs=5)  # Sunday
    assert predict_meal(model, '2027-01-08', 'Lunch', 100)['prediction'] == pytest.approx(40, abs=5)  # Friday


def test_incomplete_meal_is_skipped(db, database, monkeypatch):
    add_attendance(database, 31)
    save_meal_attendance(TODAY, 'Lunch', {1: True})  # only 1 of 10 students is marked
    from core.data_to_pandas import export_attendance
    assert export_attendance() == (93, 1)


def test_too_little_data_keeps_the_old_model(db, database, admin, safe_files):
    add_attendance(database, 29)
    with pytest.raises(ExportError):
        retrain()
    assert 'The current model was kept' in admin.send('/train-model')
    assert os.listdir(safe_files) == []


def test_training_without_any_attendance_gives_a_message(db, admin):
    assert 'The current model was kept' in admin.send('/train-model')


def test_saved_prediction_stays_when_attendance_arrives(db):
    forecast = {'date': TODAY, 'meal_type': 'Lunch', 'prediction': 2}
    assert save_predictions([forecast], 'Old model')
    assert save_predictions([{**forecast, 'prediction': 3}], 'New model')
    save_meal_attendance(TODAY, 'Lunch', {1: True, 2: False, 3: True})
    assert db('SELECT Predicted_Students, Prediction_Model, Total_Present FROM daily_meal_summary') == [
        (3, 'New model', 2)]


def test_tests_do_not_write_to_the_real_model(safe_files):
    from ml import train_model
    assert train_model.MODEL_PATH != MODEL_PATH
