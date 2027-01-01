"""
Step 1 of the ML pipeline: MySQL -> data/attendance_summary.csv
"""
import os
import sys

import pandas as pd
from mysql.connector import Error

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from core.db_connection import create_connection, close_connection

OUTPUT_PATH = os.path.join(project_root, 'data', 'attendance_summary.csv')
MIN_DAYS = 30         # fewer days than this are not enough to learn a pattern
MIN_RECORDED = 0.8    # skip a meal if fewer of the students were marked


class ExportError(Exception):
    """The attendance could not be exported. The old file is left as it was."""


QUERY = """
SELECT
    da.date,
    da.meal_type,
    COUNT(*) AS registered_students,
    SUM(da.is_present = 1) AS actual_attended,
    EXISTS (
        SELECT 1 FROM special_events se
        WHERE se.event_date = da.date AND se.impact_factor < 1
    ) AS is_holiday,
    (SELECT COUNT(*) FROM students s WHERE s.join_date <= da.date) AS expected_students
FROM daily_attendance da
WHERE da.date <= CURDATE()
GROUP BY da.date, da.meal_type
ORDER BY da.date, da.meal_type
"""


def export_attendance():
    """
    Export one row per complete meal. Returns (rows saved, incomplete meals skipped).
    Raises ExportError, without touching the old file, if there is not enough data.
    """
    connection = create_connection()
    if connection is None:
        raise ExportError('Could not connect to the database.')
    try:
        cursor = connection.cursor()
        cursor.execute(QUERY)
        df = pd.DataFrame(cursor.fetchall(), columns=[c[0].lower() for c in cursor.description])
        cursor.close()
    except Error as e:
        raise ExportError(f'Could not read attendance: {e}') from e
    finally:
        close_connection(connection)

    complete = df['registered_students'] >= df['expected_students'] * MIN_RECORDED
    skipped = int((~complete).sum())
    df = df[complete].drop(columns='expected_students')

    days = df['date'].nunique()
    if days < MIN_DAYS:
        raise ExportError(f'Only {days} days have complete attendance. At least {MIN_DAYS} are needed.')

    df['actual_attended'] = df['actual_attended'].astype(int)
    df.to_csv(OUTPUT_PATH, index=False)
    return len(df), skipped


def main():
    try:
        rows, skipped = export_attendance()
    except ExportError as e:
        print(f"{e} {OUTPUT_PATH} was not changed.")
        return 1
    print(f"Saved {rows} meals to {OUTPUT_PATH} ({skipped} incomplete meals skipped)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
