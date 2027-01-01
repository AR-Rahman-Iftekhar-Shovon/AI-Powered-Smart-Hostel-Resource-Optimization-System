"""
Create the weekly food menu tables and add a starting menu.

    py -3.12 core/setup_menu.py

Safe to run again: existing tables and an existing menu are never changed.

The dishes follow common hostel food in Bangladesh. The amounts are ASSUMPTIONS (raw
weight per student, before cooking). The mess manager should replace them with real ones.
"""
import os
import sys

from mysql.connector import Error

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.db_connection import create_connection, close_connection

TABLES = [
    """
    CREATE TABLE IF NOT EXISTS menu_items (
        Item_ID INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
        Name VARCHAR(60) NOT NULL UNIQUE,
        Unit ENUM('g', 'piece') NOT NULL,
        Amount_Per_Student DECIMAL(7,2) NOT NULL,
        CONSTRAINT Positive_Amount CHECK (Amount_Per_Student > 0)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS weekly_menu (
        Menu_ID INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
        Day_Of_Week ENUM('Saturday','Sunday','Monday','Tuesday','Wednesday','Thursday','Friday') NOT NULL,
        Meal_Type ENUM('Breakfast','Lunch','Dinner') NOT NULL,
        Item_ID INT NOT NULL,
        UNIQUE KEY Unique_Menu_Item (Day_Of_Week, Meal_Type, Item_ID),
        FOREIGN KEY (Item_ID) REFERENCES menu_items (Item_ID)
    )
    """,
]

ITEMS = {  # name: (unit, raw amount per student)
    'Rice': ('g', 150),
    'Polao rice': ('g', 130),
    'Khichuri rice': ('g', 90),
    'Moong dal': ('g', 30),
    'Masoor dal': ('g', 30),
    'Paratha': ('piece', 2),
    'Ruti': ('piece', 3),
    'Egg': ('piece', 1),
    'Banana': ('piece', 1),
    'Potato': ('g', 100),
    'Mixed vegetables': ('g', 120),
    'Leafy greens': ('g', 80),
    'Chicken': ('g', 130),
    'Beef': ('g', 90),
    'Rui fish': ('g', 100),
    'Pangas fish': ('g', 110),
    'Cucumber salad': ('g', 40),
}

MENU = {  # day: (breakfast, lunch, dinner)
    'Saturday': (['Paratha', 'Masoor dal', 'Egg'],
                 ['Rice', 'Pangas fish', 'Mixed vegetables', 'Masoor dal'],
                 ['Rice', 'Egg', 'Potato', 'Masoor dal']),
    'Sunday': (['Ruti', 'Mixed vegetables', 'Egg'],
               ['Rice', 'Chicken', 'Leafy greens', 'Masoor dal'],
               ['Rice', 'Rui fish', 'Mixed vegetables', 'Masoor dal']),
    'Monday': (['Khichuri rice', 'Moong dal', 'Egg'],
               ['Rice', 'Rui fish', 'Potato', 'Masoor dal'],
               ['Rice', 'Chicken', 'Mixed vegetables', 'Masoor dal']),
    'Tuesday': (['Paratha', 'Mixed vegetables', 'Banana'],
                ['Rice', 'Egg', 'Leafy greens', 'Masoor dal'],
                ['Rice', 'Pangas fish', 'Potato', 'Masoor dal']),
    'Wednesday': (['Ruti', 'Masoor dal', 'Egg'],
                  ['Rice', 'Chicken', 'Mixed vegetables', 'Masoor dal'],
                  ['Rice', 'Egg', 'Potato', 'Masoor dal']),
    'Thursday': (['Khichuri rice', 'Moong dal', 'Egg'],
                 ['Rice', 'Rui fish', 'Leafy greens', 'Masoor dal'],
                 ['Rice', 'Chicken', 'Mixed vegetables', 'Masoor dal']),
    'Friday': (['Paratha', 'Potato', 'Banana'],
               ['Polao rice', 'Beef', 'Cucumber salad'],
               ['Rice', 'Egg', 'Mixed vegetables', 'Masoor dal']),
}


def main():
    connection = create_connection()
    if not connection:
        return 1
    cursor = connection.cursor()
    try:
        for statement in TABLES:
            cursor.execute(statement)
        cursor.execute('SELECT (SELECT COUNT(*) FROM menu_items) + (SELECT COUNT(*) FROM weekly_menu)')
        if cursor.fetchone()[0]:
            print('A menu already exists. Nothing was changed.')
            return 0

        cursor.executemany('INSERT INTO menu_items (Name, Unit, Amount_Per_Student) VALUES (%s, %s, %s)',
                           [(name, unit, amount) for name, (unit, amount) in ITEMS.items()])
        cursor.execute('SELECT Name, Item_ID FROM menu_items')
        ids = dict(cursor.fetchall())
        rows = [(day, meal, ids[item])
                for day, meals in MENU.items()
                for meal, items in zip(('Breakfast', 'Lunch', 'Dinner'), meals)
                for item in items]
        cursor.executemany('INSERT INTO weekly_menu (Day_Of_Week, Meal_Type, Item_ID) VALUES (%s, %s, %s)', rows)
        connection.commit()
        print(f'Added {len(ITEMS)} food items and {len(rows)} menu entries.')
        return 0
    except Error as e:
        connection.rollback()
        print(f'Error setting up the menu: {e}')
        return 1
    finally:
        cursor.close()
        close_connection(connection)


if __name__ == '__main__':
    sys.exit(main())
