"""
Read and change the weekly food menu (tables menu_items and weekly_menu).
"""
from decimal import ROUND_CEILING, Decimal

from mysql.connector import Error

from core.db_connection import create_connection, close_connection

DAYS = ('Saturday', 'Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday')


def _read(query):
    """Run a SELECT. Returns a list of dictionaries, or None if it failed."""
    connection = create_connection()
    if not connection:
        return None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query)
        return cursor.fetchall()
    except Error as e:
        print(f"Error reading the menu: {e}")
        return None
    finally:
        close_connection(connection)


def _write(*statements):
    """Run (query, values) pairs in one transaction. Returns True if all were saved."""
    connection = create_connection()
    if not connection:
        return False
    try:
        cursor = connection.cursor()
        for query, values in statements:
            cursor.execute(query, values)
        connection.commit()
        return True
    except Error as e:
        connection.rollback()
        print(f"Error changing the menu: {e}")
        return False
    finally:
        close_connection(connection)


def get_menu_items():
    """All food items, with the number of meals that use each one. None on failure."""
    return _read("""
        SELECT i.Item_ID, i.Name, i.Unit, i.Amount_Per_Student, COUNT(w.Menu_ID) AS Times_Used
        FROM menu_items i
        LEFT JOIN weekly_menu w ON w.Item_ID = i.Item_ID
        GROUP BY i.Item_ID, i.Name, i.Unit, i.Amount_Per_Student
        ORDER BY i.Name
    """)


def get_weekly_menu():
    """Food items by (day, meal), for example menu[('Friday', 'Lunch')]. None on failure."""
    rows = _read("""
        SELECT w.Day_Of_Week, w.Meal_Type, i.Item_ID, i.Name, i.Unit, i.Amount_Per_Student
        FROM weekly_menu w
        JOIN menu_items i ON i.Item_ID = w.Item_ID
        ORDER BY i.Item_ID
    """)
    if rows is None:
        return None
    menu = {}
    for row in rows:
        menu.setdefault((row['Day_Of_Week'], row['Meal_Type']), []).append(row)
    return menu


def food_needed(forecasts, menu):
    """
    Food to prepare for the forecast meals (results of ml.forecasting.predict_meal).
    Returns a list of {'name', 'quantity', 'unit'}, where unit is 'kg' or 'pcs'.
    Amounts are rounded up, to the next 0.1 kg or the next piece, so the food is not short.
    """
    items, totals = {}, {}
    for forecast in forecasts:
        for food in menu.get((forecast['day'], forecast['meal_type']), []):
            items[food['Item_ID']] = food
            totals[food['Item_ID']] = (totals.get(food['Item_ID'], 0)
                                       + food['Amount_Per_Student'] * forecast['prediction'])
    needed = []
    for item_id, food in sorted(items.items()):
        if food['Unit'] == 'g':
            quantity, unit = (totals[item_id] / 1000).quantize(Decimal('0.1'), ROUND_CEILING), 'kg'
        else:
            quantity, unit = totals[item_id].quantize(Decimal('1'), ROUND_CEILING), 'pcs'
        needed.append({'name': food['Name'], 'quantity': quantity, 'unit': unit})
    return needed


def add_menu_item(name, unit, amount):
    return _write(("INSERT INTO menu_items (Name, Unit, Amount_Per_Student) VALUES (%s, %s, %s)",
                   (name, unit, amount)))


def update_menu_item(item_id, name, unit, amount):
    return _write(("UPDATE menu_items SET Name = %s, Unit = %s, Amount_Per_Student = %s WHERE Item_ID = %s",
                   (name, unit, amount, item_id)))


def delete_menu_item(item_id):
    """Fails while a meal still uses the item (foreign key)."""
    return _write(("DELETE FROM menu_items WHERE Item_ID = %s", (item_id,)))


def set_meal(day, meal_type, item_ids):
    """Replace all food items of one meal."""
    return _write(
        ("DELETE FROM weekly_menu WHERE Day_Of_Week = %s AND Meal_Type = %s", (day, meal_type)),
        *[("INSERT INTO weekly_menu (Day_Of_Week, Meal_Type, Item_ID) VALUES (%s, %s, %s)",
           (day, meal_type, item_id)) for item_id in item_ids])
