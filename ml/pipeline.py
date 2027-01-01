"""
Run the whole ML pipeline: MySQL -> features -> train/test split -> trained model.

Used by the web app, the console menu and the command line:
    py -3.12 ml/pipeline.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.data_to_pandas import ExportError, export_attendance
from ml import feature_engineering, prepare_data, train_model


def retrain():
    """
    Train on the attendance that is in the database now. Returns the model metrics.
    Raises ExportError if there is not enough data; the current model is then kept.
    """
    _, skipped = export_attendance()
    feature_engineering.main()
    prepare_data.main()
    return {**train_model.train(), 'skipped_meals': skipped}


if __name__ == "__main__":
    try:
        retrain()
    except ExportError as error:
        sys.exit(f"{error} The current model was kept.")
    train_model.print_metrics()
