"""
Step 2 of the ML pipeline: attendance_summary.csv -> attendance_features.csv
"""
import os
import sys

import pandas as pd

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from ml.forecasting import is_weekend

DATA_DIR = os.path.join(project_root, 'data')


def main():
    df = pd.read_csv(os.path.join(DATA_DIR, 'attendance_summary.csv'), parse_dates=['date'])

    df['day_of_week'] = df['date'].dt.day_name()
    df['is_weekend'] = df['date'].apply(is_weekend).astype(int)
    # The model learns this share, so it still works when the number of students changes.
    df['attendance_rate'] = (df['actual_attended'] / df['registered_students']).round(4)

    df.to_csv(os.path.join(DATA_DIR, 'attendance_features.csv'), index=False)
    print(f"Saved features for {len(df)} meals")
    print(df.head(6).to_string(index=False))


if __name__ == "__main__":
    main()
