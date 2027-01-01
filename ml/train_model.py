"""
Step 4 of the ML pipeline: compare models, then save the best one.

The models are compared on the training days only. The test days are used once, to
measure the chosen model.
"""
import json
import os
import pickle
import sys
from datetime import datetime

import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, PolynomialFeatures

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from ml.forecasting import FEATURES, MODEL_PATH

DATA_DIR = os.path.join(project_root, 'data')
METRICS_PATH = os.path.join(project_root, 'ml', 'model_metrics.json')
TARGET = 'attendance_rate'
BASELINE = 'Overall average'
# A more complex model must beat a simpler one by this much to be chosen.
MIN_IMPROVEMENT = 0.05


def candidates():
    """Models to compare, from simplest to most complex."""
    def encoder():
        return make_column_transformer(
            (OneHotEncoder(handle_unknown='ignore', sparse_output=False), ['day_of_week', 'meal_type']),
            remainder='passthrough')

    return {
        BASELINE: DummyRegressor(),
        'Linear Regression': make_pipeline(encoder(), LinearRegression()),
        # Also learns pairs, such as "Friday breakfast" or "holiday lunch"
        'Ridge Regression with pairs': make_pipeline(
            encoder(), PolynomialFeatures(interaction_only=True, include_bias=False), Ridge(alpha=1.0)),
        'Random Forest': make_pipeline(
            encoder(), RandomForestRegressor(n_estimators=200, min_samples_leaf=3, random_state=42)),
    }


def predict_counts(model, df):
    """Predicted number of students for each row."""
    return (model.predict(df[FEATURES]).clip(0, 1) * df['registered_students']).round()


def cross_validate(model, df):
    """Average error in students. Each fold tests on days after its training days."""
    days = sorted(df['date'].unique())
    errors = []
    for train_idx, test_idx in TimeSeriesSplit(n_splits=5).split(days):
        train_part = df[df['date'].isin([days[i] for i in train_idx])]
        test_part = df[df['date'].isin([days[i] for i in test_idx])]
        model.fit(train_part[FEATURES], train_part[TARGET])
        errors.append(mean_absolute_error(test_part['actual_attended'], predict_counts(model, test_part)))
    return sum(errors) / len(errors)


def train():
    """Compare, choose, test and save a model. Returns its metrics."""
    train_df = pd.read_csv(os.path.join(DATA_DIR, 'train_data.csv'))
    test_df = pd.read_csv(os.path.join(DATA_DIR, 'test_data.csv'))

    models = candidates()
    cv_errors = {name: cross_validate(model, train_df) for name, model in models.items()}
    best = BASELINE
    for name in models:
        if cv_errors[name] < cv_errors[best] * (1 - MIN_IMPROVEMENT):
            best = name

    def test_error(name):
        models[name].fit(train_df[FEATURES], train_df[TARGET])
        predicted = predict_counts(models[name], test_df)
        return (mean_absolute_error(test_df['actual_attended'], predicted),
                r2_score(test_df['actual_attended'], predicted))

    baseline_mae, _ = test_error(BASELINE)
    test_mae, test_r2 = test_error(best)

    metrics = {
        'model': best,
        'test_mae': round(test_mae, 2),
        'test_r2': round(test_r2, 4),
        'baseline_mae': round(baseline_mae, 2),
        'average_attendance': round(float(test_df['actual_attended'].mean()), 1),
        'cv_mae': {name: round(error, 2) for name, error in cv_errors.items()},
        'train_records': len(train_df),
        'test_records': len(test_df),
        'test_from': test_df['date'].min(),
        'test_to': test_df['date'].max(),
        'trained_at': datetime.now().strftime('%Y-%m-%d %H:%M'),
    }

    # The test is done, so the saved model can learn from every day.
    all_df = pd.concat([train_df, test_df])
    final_model = models[best].fit(all_df[FEATURES], all_df[TARGET])
    with open(MODEL_PATH, 'wb') as f:
        pickle.dump(final_model, f)
    with open(METRICS_PATH, 'w', encoding='utf-8') as f:
        json.dump(metrics, f, indent=2)
    return metrics


def print_metrics():
    """Print the results of the last training."""
    with open(METRICS_PATH, encoding='utf-8') as f:
        metrics = json.load(f)
    print("Average error on later days, in students (cross-validation):")
    for name, error in metrics['cv_mae'].items():
        print(f"  {name:<30} {error:>6.2f}{'  <- chosen' if name == metrics['model'] else ''}")
    print(f"\nTest on {metrics['test_from']} to {metrics['test_to']} ({metrics['test_records']} meals):")
    print(f"  Average error: {metrics['test_mae']} students (average attendance {metrics['average_attendance']})")
    print(f"  Baseline error: {metrics['baseline_mae']} students")
    print(f"  R2: {metrics['test_r2']}")
    print(f"\nSaved {MODEL_PATH}")


if __name__ == "__main__":
    train()
    print_metrics()
