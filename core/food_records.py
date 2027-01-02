"""
Food weights of each meal: how much was cooked and left over, and how much the forecast
would have needed. They are stored in daily_meal_summary.
"""
from mysql.connector import Error

from core.db_connection import create_connection, close_connection

MAX_KG = 2000        # per meal, catches typing mistakes
MIN_RECORDED = 0.8   # same rule as training: fewer marked students say too little about the meal


def read_weights(cooked, left):
    """Turn two form texts into (cooked, left) in kg. Raises ValueError with a clear message."""
    try:
        cooked, left = round(float(cooked), 2), round(float(left), 2)
    except ValueError:
        raise ValueError('Enter both weights as numbers.') from None
    if not 0 < cooked <= MAX_KG:
        raise ValueError(f'The cooked food must be more than 0 and at most {MAX_KG} kg.')
    if not 0 <= left <= cooked:
        raise ValueError('The food left over cannot be below 0 or more than the food cooked.')
    return cooked, left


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
        print(f"Error changing food weights: {e}")
        return False
    finally:
        close_connection(connection)


def _read(query, values):
    """Run a SELECT. Returns a list of dictionaries, or None if it failed."""
    connection = create_connection()
    if not connection:
        return None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, values)
        return cursor.fetchall()
    except Error as e:
        print(f"Error reading food weights: {e}")
        return None
    finally:
        close_connection(connection)


def save_food_record(date, meal_type, cooked, left):
    """Save or correct the weights of one meal. Attendance and a saved forecast are not touched."""
    return _write(("""
        INSERT INTO daily_meal_summary
            (Date, Meal_Type, Total_Present, Food_Prepared_Kg, Food_Consumed_Kg, Wastage_Kg)
        VALUES (%s, %s, 0, %s, %s, %s) AS new
        ON DUPLICATE KEY UPDATE Food_Prepared_Kg = new.Food_Prepared_Kg,
                                Food_Consumed_Kg = new.Food_Consumed_Kg,
                                Wastage_Kg = new.Wastage_Kg
    """, (date, meal_type, cooked, round(cooked - left, 2), left)))


def delete_food_record(date, meal_type):
    """Remove the weights of one meal. The row stays if it has attendance or a saved forecast."""
    meal = (date, meal_type)
    return _write(
        ("UPDATE daily_meal_summary SET Food_Prepared_Kg = NULL, Food_Consumed_Kg = NULL, Wastage_Kg = NULL "
         "WHERE Date = %s AND Meal_Type = %s", meal),
        ("DELETE FROM daily_meal_summary WHERE Date = %s AND Meal_Type = %s AND Predicted_Students IS NULL "
         "AND NOT EXISTS (SELECT 1 FROM daily_attendance WHERE Date = %s AND Meal_Type = %s)", meal + meal))


def get_food_record(date, meal_type):
    """The weights of one meal in a list, or [] if there are none. None on failure."""
    return _read("""
        SELECT Food_Prepared_Kg, Wastage_Kg FROM daily_meal_summary
        WHERE Date = %s AND Meal_Type = %s AND Food_Prepared_Kg IS NOT NULL
    """, (date, meal_type))


def get_food_records(days=7):
    """All meals of the last days that have food weights, newest day first. None on failure."""
    return _read("""
        SELECT dms.Date, dms.Meal_Type, dms.Total_Present, dms.Food_Prepared_Kg, dms.Food_Consumed_Kg,
               dms.Wastage_Kg, dms.Predicted_Students,
               (SELECT COUNT(*) FROM daily_attendance da
                WHERE da.Date = dms.Date AND da.Meal_Type = dms.Meal_Type) AS Marked,
               (SELECT COUNT(*) FROM students s
                WHERE s.Join_Date <= dms.Date OR s.Join_Date IS NULL) AS Expected
        FROM daily_meal_summary dms
        JOIN (SELECT DISTINCT Date FROM daily_meal_summary WHERE Wastage_Kg IS NOT NULL
              ORDER BY Date DESC LIMIT %s) recent ON recent.Date = dms.Date
        WHERE dms.Wastage_Kg IS NOT NULL
        ORDER BY dms.Date DESC, dms.Meal_Type
    """, (days,))


def compare_with_forecast(record, forecast):
    """
    What would have happened if the kitchen had cooked for the forecast.

    needed = forecast students x the kg each student really ate at this meal. Returns needed,
    left (too much food) and short (too little), in kg. Returns None without enough attendance.
    """
    present, eaten = record['Total_Present'], float(record['Food_Consumed_Kg'])
    if not present or not eaten or record['Marked'] < record['Expected'] * MIN_RECORDED:
        return None
    needed = forecast * eaten / present
    return {'needed': needed, 'left': max(0.0, needed - eaten), 'short': max(0.0, eaten - needed)}
