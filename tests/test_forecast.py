"""Forecast rules and the cooking list. No database needed."""
from datetime import date, timedelta
from decimal import Decimal

import pytest

from core.menu_operations import food_needed
from ml.forecasting import MEAL_TYPES, create_features, load_model, predict_meal, predict_next_days


class FixedModel:
    """Always predicts the same share of students."""
    def __init__(self, share):
        self.share = share

    def predict(self, _):
        return [self.share]


@pytest.mark.parametrize('day, weekend', [
    ('2026-12-31', 0),  # Thursday
    ('2027-01-01', 1),  # Friday
    ('2027-01-02', 1),  # Saturday
    ('2027-01-03', 0),  # Sunday
])
def test_weekend_is_friday_and_saturday(day, weekend):
    assert create_features(day, 'Lunch')['is_weekend'] == weekend


def test_public_holiday_is_used():
    assert create_features('2027-02-21', 'Lunch', {'2027-02-21'})['is_holiday'] == 1
    assert create_features('2027-02-22', 'Lunch', {'2027-02-21'})['is_holiday'] == 0


@pytest.mark.parametrize('share, students, expected', [
    (0.5, 160, 80),
    (0.5, 10, 5),     # follows the number of students
    (-0.3, 160, 0),   # never below zero
    (1.4, 160, 160),  # never more than all students
    (0.5, 0, 0),
])
def test_share_becomes_a_possible_number_of_students(share, students, expected):
    assert predict_meal(FixedModel(share), '2027-01-03', 'Lunch', students)['prediction'] == expected


def test_week_starts_tomorrow():
    week = predict_next_days(FixedModel(0.5), 'Lunch', 100)
    assert [day['date'] for day in week] == [(date.today() + timedelta(days=i)).isoformat() for i in range(1, 8)]


def test_saved_model_learned_the_weekend_and_holidays():
    model = load_model()
    for meal in MEAL_TYPES:
        sunday = predict_meal(model, '2027-01-03', meal, 160)['prediction']
        friday = predict_meal(model, '2027-01-08', meal, 160)['prediction']
        holiday = predict_meal(model, '2027-01-03', meal, 160, {'2027-01-03'})['prediction']
        assert 0 < friday < sunday <= 160
        assert holiday < sunday


def food(item_id, name, unit, amount):
    return {'Item_ID': item_id, 'Name': name, 'Unit': unit, 'Amount_Per_Student': Decimal(amount)}


RICE, EGG = food(1, 'Rice', 'g', '150'), food(2, 'Egg', 'piece', '0.5')


def test_cooking_list_multiplies_and_rounds_up():
    lunch = {'day': 'Sunday', 'meal_type': 'Lunch', 'prediction': 137}
    assert food_needed([lunch], {('Sunday', 'Lunch'): [RICE, EGG]}) == [
        {'name': 'Rice', 'quantity': Decimal('20.6'), 'unit': 'kg'},  # 20.55
        {'name': 'Egg', 'quantity': Decimal('69'), 'unit': 'pcs'},    # 68.5
    ]


def test_same_food_in_two_meals_is_added_together():
    meals = [{'day': 'Sunday', 'meal_type': meal, 'prediction': 100} for meal in ('Lunch', 'Dinner')]
    menu = {('Sunday', 'Lunch'): [RICE], ('Sunday', 'Dinner'): [RICE]}
    assert food_needed(meals, menu) == [{'name': 'Rice', 'quantity': Decimal('30.0'), 'unit': 'kg'}]


def test_meal_without_a_menu_needs_no_food():
    assert food_needed([{'day': 'Sunday', 'meal_type': 'Lunch', 'prediction': 100}], {}) == []
