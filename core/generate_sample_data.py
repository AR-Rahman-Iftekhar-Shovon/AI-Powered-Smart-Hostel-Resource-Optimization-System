"""
Fill the database with simulated demo data.

Nothing here is a record of real people. The script invents the students and
simulates who ate each meal. Only the public holiday dates are real (Bangladesh, 2026-27).

    py -3.12 core/generate_sample_data.py

It REPLACES all students, attendance, meal summaries and special events.
The same dates and seed always produce the same data.
"""
import os
import sys
from datetime import date, datetime, time, timedelta

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.db_connection import create_connection, close_connection
from core.setup_menu import ITEMS, MENU
from ml.forecasting import is_weekend

SEED = 2026
START_DATE = date(2026, 7, 1)
ROOMS_PER_BLOCK = 20
BEDS_PER_ROOM = 4
NEW_STUDENTS = 24  # joined after START_DATE

MEALS = {  # usual share of students who eat, serving time, share the kitchen cooks for
    'Breakfast': (0.70, time(8, 0), 0.85),
    'Lunch': (0.89, time(13, 30), 0.95),
    'Dinner': (0.87, time(20, 30), 0.95),
}

# Assumed raw weight of one piece, needed because food records are in kg
PIECE_GRAMS = {'Paratha': 60, 'Ruti': 40, 'Egg': 55, 'Banana': 100}

# Source: https://www.officeholidays.com/countries/bangladesh/2026 and /2027
HOLIDAYS = [
    (date(2026, 8, 5), 'July Mass Uprising Day'),
    (date(2026, 8, 26), 'Eid-e-Miladunnabi'),
    (date(2026, 9, 4), 'Janmashtami'),
    (date(2026, 10, 20), 'Durga Puja (Navami)'),
    (date(2026, 10, 21), 'Bijoya Dashami'),
    (date(2026, 10, 22), 'Bijoya Dashami Holiday'),
    (date(2026, 11, 7), 'National Revolution and Solidarity Day'),
    (date(2026, 12, 16), 'Victory Day'),
    (date(2026, 12, 25), 'Christmas Day'),
    (date(2027, 1, 24), 'Shab e-Barat'),
    (date(2027, 2, 21), "Language Martyrs' Day"),
    (date(2027, 3, 8), 'Eid al-Fitr Holiday'),
    (date(2027, 3, 9), 'Eid al-Fitr Holiday'),
    (date(2027, 3, 10), 'Eid al-Fitr'),
    (date(2027, 3, 11), 'Eid al-Fitr Holiday'),
    (date(2027, 3, 12), 'Eid al-Fitr Holiday'),
]

# Block A is for men and block B is for women.
FIRST_NAMES = {
    'A': ['Abir', 'Arif', 'Asif', 'Fahim', 'Farhan', 'Hasib', 'Imran', 'Jubair', 'Kamrul', 'Mahmud',
          'Mehedi', 'Nayeem', 'Rafiq', 'Rakib', 'Sabbir', 'Sadman', 'Sakib', 'Tanvir', 'Tareq', 'Zahid'],
    'B': ['Anika', 'Ayesha', 'Farzana', 'Fatema', 'Jarin', 'Lamia', 'Mim', 'Nabila', 'Nadia', 'Nusrat',
          'Raisa', 'Rumana', 'Sabrina', 'Sadia', 'Salma', 'Sharmin', 'Sumaiya', 'Tania', 'Tasnim', 'Tisha'],
}
LAST_NAMES = {
    'A': ['Ahmed', 'Alam', 'Chowdhury', 'Hossain', 'Islam', 'Kabir', 'Khan', 'Miah', 'Rahman', 'Uddin'],
    'B': ['Ahmed', 'Akter', 'Chowdhury', 'Islam', 'Jahan', 'Khan', 'Khatun', 'Rahman', 'Sultana', 'Yasmin'],
}
DEPARTMENTS = {'CSE': 0.24, 'EEE': 0.18, 'BBA': 0.14, 'SWE': 0.10, 'CE': 0.10, 'ME': 0.08,
               'ENG': 0.06, 'LAW': 0.04, 'ARCH': 0.03, 'CHEM': 0.03}


def kg_per_student(day, meal):
    """Raw food one student gets at a meal, from the starting menu in core/setup_menu.py."""
    foods = MENU[day.strftime('%A')][list(MEALS).index(meal)]
    grams = sum(ITEMS[food][1] * (PIECE_GRAMS[food] if ITEMS[food][0] == 'piece' else 1) for food in foods)
    return grams / 1000


def build_students(rng):
    """Returns rows of (id, name, room, department, join date)."""
    people = []
    for block in ('A', 'B'):
        names = [f'{first} {last}' for first in FIRST_NAMES[block] for last in LAST_NAMES[block]]
        names = rng.choice(names, ROOMS_PER_BLOCK * BEDS_PER_ROOM, replace=False)
        for i, name in enumerate(names):
            room = i // BEDS_PER_ROOM
            people.append((str(name), f'{block}-{room // 10 + 1}{room % 10 + 1:02d}'))

    newcomers = set(rng.choice(len(people), NEW_STUDENTS, replace=False).tolist())
    students = []
    for i, (name, room) in enumerate(people):
        if i in newcomers:
            joined = START_DATE + timedelta(days=int(rng.integers(5, 75)))
        else:
            joined = START_DATE - timedelta(days=int(rng.integers(30, 1000)))
        department = str(rng.choice(list(DEPARTMENTS), p=list(DEPARTMENTS.values())))
        students.append((i + 1, name, room, department, joined))
    return students


def simulate_meals(rng, students, end_date):
    """Returns (attendance rows, meal summary rows) from START_DATE to end_date."""
    n = len(students)
    joined = np.array([s[4] for s in students])
    holidays = {day for day, _ in HOLIDAYS}
    days = [START_DATE + timedelta(days=i) for i in range((end_date - START_DATE).days + 1)]

    # Habits differ between students: some skip breakfast, some go home every weekend.
    habits = {meal: rng.beta(share * 9, (1 - share) * 9, n) for meal, (share, _, _) in MEALS.items()}
    goes_home = rng.beta(2.0, 2.6, n)

    # A student who goes home misses every meal until they return.
    away = {(day, meal): np.zeros(n, dtype=bool) for day in days for meal in MEALS}

    def mark_away(day, meals, who):
        for meal in meals:
            if (day, meal) in away:
                away[day, meal] |= who

    for day in days:
        if day.weekday() == 3:  # Thursday evening to Saturday
            leaves = rng.random(n) < goes_home
            mark_away(day, ['Dinner'], leaves & (rng.random(n) < 0.35))
            mark_away(day + timedelta(days=1), MEALS, leaves)
            mark_away(day + timedelta(days=2), ['Breakfast', 'Lunch'], leaves)
            mark_away(day + timedelta(days=2), ['Dinner'], leaves & (rng.random(n) < 0.45))
        if day in holidays and day - timedelta(days=1) not in holidays:
            length = 1
            while day + timedelta(days=length) in holidays:
                length += 1
            leaves = rng.random(n) < np.clip(goes_home + 0.10 * length, 0, 0.9)
            for i in range(length):
                mark_away(day + timedelta(days=i), MEALS, leaves)
        # Sickness, home visits and trips outside weekends
        for student in np.flatnonzero(rng.random(n) < 0.006):
            who = np.arange(n) == student
            for i in range(int(rng.integers(1, 5))):
                mark_away(day + timedelta(days=i), MEALS, who)

    attendance, summaries = [], []
    for day in days:
        registered = joined <= day
        mood = rng.normal(0, 0.035)  # weather, events and menu affect everyone on the same day
        for meal, (_, served_at, cooked_share) in MEALS.items():
            chance = habits[meal] + mood + rng.normal(0, 0.02)
            if meal == 'Breakfast' and is_weekend(day):
                chance = chance - 0.12  # people sleep late
            eats = (rng.random(n) < np.clip(chance, 0, 1)) & ~away[day, meal] & registered
            recorded_at = datetime.combine(day, served_at)
            attendance += [(i + 1, day, meal, int(eats[i]), recorded_at) for i in np.flatnonzero(registered).tolist()]

            # The kitchen cooks by habit, without a forecast.
            share = cooked_share - (0.20 if is_weekend(day) else 0)
            portion = kg_per_student(day, meal)
            prepared = float(round(registered.sum() * share * portion))
            eaten = eats.sum() * portion * rng.normal(1, 0.04)
            consumed = round(min(prepared, float(eaten)), 2)
            summaries.append((day, meal, int(eats.sum()), prepared, consumed, round(prepared - consumed, 2)))
    return attendance, summaries


def replace_data(connection, students, attendance, summaries):
    """Swap all old data for the new data in one transaction."""
    cursor = connection.cursor()
    try:
        for table in ('daily_attendance', 'daily_meal_summary', 'special_events', 'students'):
            cursor.execute(f'DELETE FROM {table}')
        cursor.executemany(
            'INSERT INTO students (Student_ID, Name, Room_NO, Department, Join_Date) VALUES (%s, %s, %s, %s, %s)',
            students)
        cursor.executemany(
            'INSERT INTO special_events (Event_Date, Event_Name, Impact_Factor, description) VALUES (%s, %s, %s, %s)',
            [(day, name, 0.5, 'Public holiday') for day, name in HOLIDAYS])
        for i in range(0, len(attendance), 5000):
            cursor.executemany(
                'INSERT INTO daily_attendance (Student_ID, Date, Meal_Type, Is_Present, Recorded_At) '
                'VALUES (%s, %s, %s, %s, %s)', attendance[i:i + 5000])
        cursor.executemany(
            'INSERT INTO daily_meal_summary (Date, Meal_Type, Total_Present, Food_Prepared_Kg, '
            'Food_Consumed_Kg, Wastage_Kg) VALUES (%s, %s, %s, %s, %s, %s)', summaries)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()


def main():
    end_date = date.today() - timedelta(days=1)
    print(f'\nThis deletes ALL current students and attendance and adds simulated data up to {end_date}.')
    if input('Type "replace" to continue: ').strip().lower() != 'replace':
        print('Cancelled. Nothing was changed.')
        return 1

    connection = create_connection()
    if not connection:
        return 1
    try:
        rng = np.random.default_rng(SEED)
        students = build_students(rng)
        attendance, summaries = simulate_meals(rng, students, end_date)
        replace_data(connection, students, attendance, summaries)
    finally:
        close_connection(connection)
    print(f'Added {len(students)} students, {len(attendance)} attendance records and {len(summaries)} meal summaries.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
