"""Food weights and the comparison with the forecast."""
from datetime import date, timedelta

import pytest

import app as web
from conftest import TODAY
from core.crud_operations import save_predictions
from core.food_records import compare_with_forecast

LUNCH = {'date': TODAY, 'meal': 'Lunch'}


def weights(db):
    return [tuple(map(float, row)) for row in
            db('SELECT Food_Prepared_Kg, Food_Consumed_Kg, Wastage_Kg FROM daily_meal_summary')]


def save(admin, cooked='50', left='8.5', **changes):
    return admin.send('/wastage/save', **{**LUNCH, 'cooked': cooked, 'left': left, **changes})


def test_save_correct_and_delete_weights(db, admin):
    assert '50 kg cooked, 8.5 kg left over' in save(admin)
    assert weights(db) == [(50, 41.5, 8.5)]

    # A second entry for the same meal must not replace the first one by accident
    page = save(admin, cooked='99')
    assert 'already has weights' in page and 'value="50"' in page
    assert weights(db) == [(50, 41.5, 8.5)]

    save(admin, cooked='60', left='0', replace='1')
    assert weights(db) == [(60, 60, 0)]

    admin.send('/wastage/delete', **LUNCH)
    assert db('SELECT COUNT(*) FROM daily_meal_summary') == [(0,)]


@pytest.mark.parametrize('changes', [
    {'cooked': '0'}, {'cooked': '-5'}, {'cooked': 'abc'}, {'cooked': 'nan'}, {'cooked': '9999'}, {'cooked': ''},
    {'left': '-1'}, {'left': '51'}, {'left': 'nan'}, {'left': ''},
    {'meal': 'Supper'}, {'date': 'not a date'},
    {'date': (date.today() + timedelta(days=1)).isoformat()},
])
def test_wrong_weights_are_refused(db, admin, changes):
    assert 'flash-error' in save(admin, **changes)
    assert db('SELECT COUNT(*) FROM daily_meal_summary') == [(0,)]


def test_weights_and_attendance_do_not_change_each_other(db, admin):
    save(admin)
    admin.send('/attendance/meal', **LUNCH, student_id=['1', '2', '3'], present=['1', '2'])
    assert db('SELECT Total_Present FROM daily_meal_summary') == [(2,)]
    assert weights(db) == [(50, 41.5, 8.5)]

    admin.send('/wastage/delete', **LUNCH)
    assert db('SELECT Total_Present, Wastage_Kg FROM daily_meal_summary') == [(2, None)]


def test_deleting_weights_keeps_a_saved_forecast(db, admin):
    save_predictions([{'date': TODAY, 'meal_type': 'Lunch', 'prediction': 2}], 'Test model')
    save(admin)
    admin.send('/wastage/delete', **LUNCH)
    assert db('SELECT Predicted_Students, Wastage_Kg FROM daily_meal_summary') == [(2, None)]


def meal(**changes):
    return {'Total_Present': 100, 'Food_Consumed_Kg': 40, 'Marked': 150, 'Expected': 150, **changes}


def test_comparison_uses_the_weight_each_student_ate():
    assert compare_with_forecast(meal(), 110) == pytest.approx({'needed': 44, 'left': 4, 'short': 0})
    assert compare_with_forecast(meal(), 90) == pytest.approx({'needed': 36, 'left': 0, 'short': 4})


@pytest.mark.parametrize('changes', [{'Total_Present': 0}, {'Food_Consumed_Kg': 0}, {'Marked': 10}])
def test_no_comparison_without_enough_attendance(changes):
    assert compare_with_forecast(meal(**changes), 110) is None


def test_page_compares_with_the_saved_forecast(db, admin):
    save_predictions([{'date': TODAY, 'meal_type': 'Lunch', 'prediction': 3}], 'Test model')
    save(admin, cooked='5', left='3')
    assert 'Needs attendance' in admin.get('/wastage').text
    admin.send('/attendance/meal', **LUNCH, student_id=['1', '2', '3'], present=['1', '2'])
    page = admin.get('/wastage').text  # 2 kg for 2 students, so 3 students need 3 kg
    assert '3.0 kg</span>' in page and '1.0 kg left' in page


def test_page_works_without_a_model(db, admin, monkeypatch):
    save(admin)
    monkeypatch.setattr(web, 'load_model', lambda: None)
    assert 'No forecast available' in admin.get('/wastage').text
