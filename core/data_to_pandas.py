"""
Step 1 of the ML pipeline: MySQL -> data/attendance_summary.csv
"""
import os
import sys

import pandas as pd

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from core.db_connection import create_connection, close_connection

OUTPUT_PATH = os.path.join(project_root, 'data', 'attendance_summary.csv')

QUERY = """
SELECT
    da.date,
    da.meal_type,
    COUNT(*) AS registered_students,
    SUM(da.is_present = 1) AS actual_attended,
    EXISTS (
        SELECT 1 FROM special_events se
        WHERE se.event_date = da.date AND se.impact_factor < 1
    ) AS is_holiday
FROM daily_attendance da
GROUP BY da.date, da.meal_type
ORDER BY da.date, da.meal_type
"""


def main():
    """Export one row per meal. Returns the number of rows, or None on failure."""
    connection = create_connection()
    if connection is None:
        return None
    try:
        cursor = connection.cursor()
        cursor.execute(QUERY)
        df = pd.DataFrame(cursor.fetchall(), columns=[c[0].lower() for c in cursor.description])
        cursor.close()
    finally:
        close_connection(connection)

    df['actual_attended'] = df['actual_attended'].astype(int)
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"Saved {len(df)} rows to {OUTPUT_PATH}")
    return len(df)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
