"""
Step 3 of the ML pipeline: attendance_features.csv -> train_data.csv, test_data.csv

The split is by date: the model learns from the older 80% of days and is tested on
the newest 20%. A random split would let it see days from the same week as the test.
"""
import os

import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
TEST_SHARE = 0.2


def main():
    df = pd.read_csv(os.path.join(DATA_DIR, 'attendance_features.csv'))
    days = sorted(df['date'].unique())
    first_test_day = days[int(len(days) * (1 - TEST_SHARE))]

    train_df = df[df['date'] < first_test_day]
    test_df = df[df['date'] >= first_test_day]
    train_df.to_csv(os.path.join(DATA_DIR, 'train_data.csv'), index=False)
    test_df.to_csv(os.path.join(DATA_DIR, 'test_data.csv'), index=False)

    for name, part in (('Training', train_df), ('Testing', test_df)):
        print(f"{name}: {len(part)} meals, {part['date'].min()} to {part['date'].max()}")


if __name__ == "__main__":
    main()
