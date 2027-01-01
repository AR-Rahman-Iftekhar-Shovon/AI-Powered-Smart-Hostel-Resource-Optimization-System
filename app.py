"""
═══════════════════════════════════════════════════════════════
  SMART HOSTEL AI — FLASK WEB APPLICATION
  Author : AR Rahman Iftekhar Shovon
  Project: AI-Driven Smart Hostel Resource Optimization System
═══════════════════════════════════════════════════════════════
"""

from flask import Flask, render_template, request, redirect, url_for, session, flash
from functools import wraps
from datetime import datetime, timedelta
import sys
import os
import pickle
import secrets
import pandas as pd
from werkzeug.security import check_password_hash

# ── Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# ════════════════════════════════════════
#  IMPORT CORE MODULES
# ════════════════════════════════════════
try:
    from core.db_connection import create_connection, close_connection
    from core.crud_operations import (
        insert_student,
        get_all_students,
        get_student_by_id,
        update_student,
        delete_student,
        insert_attendance,
        get_attendance_by_date,
        delete_attendance,
    )
    from core.advanced_queries import (
        query_1_student_attendance_summary,
        query_2_meal_wise_attendance,
        query_3_students_above_average_attendance,
        query_6_low_attendance_students,
    )
    DB_CONNECTED = True
except Exception as e:
    print(f"[WARNING] Core modules error: {e}")
    DB_CONNECTED = False


# ════════════════════════════════════════
#  ML WRAPPER FUNCTIONS
#  (predict.py & train_model.py have no
#   callable functions — all module-level)
#  So we wrap them here directly.
# ════════════════════════════════════════

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH   = os.path.join(PROJECT_ROOT, 'ml', 'trained_model.pkl')

def _load_model():
    """Load trained model from pkl file"""
    if not os.path.exists(MODEL_PATH):
        return None
    with open(MODEL_PATH, 'rb') as f:
        return pickle.load(f)

def _create_features(date_str, meal_type):
    """Create feature dict from date and meal type — mirrors predict.py logic"""
    date_obj        = datetime.strptime(date_str, '%Y-%m-%d')
    day_of_week_num = date_obj.weekday()
    is_weekend      = 1 if day_of_week_num >= 5 else 0
    month           = date_obj.month
    day_of_month    = date_obj.day
    meal_mapping    = {'Breakfast': 0, 'Lunch': 1, 'Dinner': 2}
    meal_encoded    = meal_mapping.get(meal_type, 1)

    return {
        'day_of_week_num' : day_of_week_num,
        'is_weekend'      : is_weekend,
        'month'           : month,
        'day_of_month'    : day_of_month,
        'meal_type_encoded': meal_encoded,
    }, date_obj

def predict_tomorrow():
    """Predict attendance for tomorrow (Lunch)"""
    model = _load_model()
    if model is None:
        return None

    tomorrow     = datetime.now() + timedelta(days=1)
    date_str     = tomorrow.strftime('%Y-%m-%d')
    features, dt = _create_features(date_str, 'Lunch')
    feature_df   = pd.DataFrame([features])
    predict   = round(model.predict(feature_df)[0])
    food_kg      = round(predict * 0.25, 2)

    return {
        'date'       : date_str,
        'day'        : dt.strftime('%A'),
        'is_weekend' : features['is_weekend'],
        'prediction' : predict,
        'food_kg'    : food_kg,
    }

def predict_next_7_days():
    """Predict attendance for next 7 days (Lunch)"""
    model = _load_model()
    if model is None:
        return []

    results = []
    for i in range(1, 8):
        future_date  = datetime.now() + timedelta(days=i)
        date_str     = future_date.strftime('%Y-%m-%d')
        features, dt = _create_features(date_str, 'Lunch')
        feature_df   = pd.DataFrame([features])
        predict   = round(model.predict(feature_df)[0])
        food_kg      = round(predict * 0.25, 2)

        results.append({
            'date'       : date_str,
            'day'        : dt.strftime('%A'),
            'is_weekend' : features['is_weekend'],
            'predict'    : predict,
            'prediction' : predict,
            'food_kg'    : food_kg,
        })

    return results

def run_train_model():
    """
    Retrain model using existing train_data.csv & test_data.csv
    Mirrors train_model.py logic directly
    """
    from sklearn.linear_model import LinearRegression
    from sklearn.metrics import mean_absolute_error, r2_score
    import numpy as np

    train_path = os.path.join(PROJECT_ROOT, 'data', 'train_data.csv')
    test_path  = os.path.join(PROJECT_ROOT, 'data', 'test_data.csv')

    if not os.path.exists(train_path) or not os.path.exists(test_path):
        return None, "Train/test data files not found. Run prepare_data.py first."

    train_df = pd.read_csv(train_path)
    test_df  = pd.read_csv(test_path)

    feature_columns = [
        'day_of_week_num', 'is_weekend', 'month',
        'day_of_month', 'meal_type_encoded'
    ]
    target_column = 'actual_attended'

    X_train = train_df[feature_columns]
    y_train = train_df[target_column]
    X_test  = test_df[feature_columns]
    y_test  = test_df[target_column]

    model = LinearRegression()
    model.fit(X_train, y_train)

    y_test_pred = model.predict(X_test)
    test_mae    = round(mean_absolute_error(y_test, y_test_pred), 2)
    test_r2     = round(r2_score(y_test, y_test_pred), 4)

    # Save model
    with open(MODEL_PATH, 'wb') as f:
        pickle.dump(model, f)

    result = {
        'test_mae'       : test_mae,
        'test_r2'        : test_r2,
        'train_records'  : len(train_df),
        'test_records'   : len(test_df),
        'model_path'     : MODEL_PATH,
    }
    return result, None


# ════════════════════════════════════════
#  APP SETUP
# ════════════════════════════════════════
app = Flask(__name__)

try:
    from core import config
except ImportError:
    config = None

ADMIN_USERNAME      = getattr(config, 'ADMIN_USERNAME', '')
ADMIN_PASSWORD_HASH = getattr(config, 'ADMIN_PASSWORD_HASH', '')

# Without a configured key, use a random one: safe, but logins end on restart.
app.secret_key = getattr(config, 'SECRET_KEY', '') or secrets.token_hex(32)


# ════════════════════════════════════════
#  LOGIN REQUIRED DECORATOR
# ════════════════════════════════════════
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'username' not in session:
            flash('Please login first.', 'info')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ════════════════════════════════════════
#  HOME
# ════════════════════════════════════════
@app.route('/')
def home():
    if 'username' in session:
        return redirect(url_for('dashboard'))
    return render_template('home.html')


# ════════════════════════════════════════
#  AUTH
# ════════════════════════════════════════
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'username' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not ADMIN_USERNAME or not ADMIN_PASSWORD_HASH:
            flash('Admin login is not set up. Add it to core/config.py.', 'error')
        elif username == ADMIN_USERNAME and check_password_hash(ADMIN_PASSWORD_HASH, password):
            session['username'] = username
            session['role']     = 'admin'
            flash(f'Welcome back, {username}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'error')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


# ════════════════════════════════════════
#  DASHBOARD
# ════════════════════════════════════════
@app.route('/dashboard')
@login_required
def dashboard():
    stats = {
        'total_students'  : 0,
        'present_today'   : 0,
        'predicted_meals' : 0,
        'wastage_kg'      : 0.0,
        'attendance_rate' : 0.0,
    }
    chart_labels    = []
    chart_actual    = []
    chart_predicted = []

    try:
        conn   = create_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM students")
        stats['total_students'] = cursor.fetchone()[0]

        today = datetime.now().strftime('%Y-%m-%d')
        cursor.execute("""
            SELECT COUNT(DISTINCT Student_ID)
            FROM daily_attendance
            WHERE Date = %s AND Is_Present = 1
        """, (today,))
        stats['present_today'] = cursor.fetchone()[0]

        if stats['total_students'] > 0:
            stats['attendance_rate'] = round(
                (stats['present_today'] / stats['total_students']) * 100, 1
            )

        # Last prediction from meal summary
        cursor.execute("""
            SELECT total_present FROM daily_meal_summary
            ORDER BY date DESC LIMIT 1
        """)
        row = cursor.fetchone()
        if row:
            stats['predicted_meals'] = row[0]

        # Chart — last 7 days Lunch attendance
        cursor.execute("""
            SELECT Date,
                   SUM(CASE WHEN Is_Present = 1 THEN 1 ELSE 0 END) as cnt
            FROM daily_attendance
            WHERE Meal_Type = 'Lunch'
            GROUP BY Date
            ORDER BY Date DESC
            LIMIT 7
        """)
        rows = cursor.fetchall()
        for r in reversed(rows):
            chart_labels.append(str(r[0]))
            chart_actual.append(int(r[1]))

        # Use ML model for predicted line if available
        model = _load_model()
        if model and chart_labels:
            for label in chart_labels:
                feats, _ = _create_features(label, 'Lunch')
                pred = round(model.predict(pd.DataFrame([feats]))[0])
                chart_predicted.append(pred)
        else:
            chart_predicted = chart_actual  # fallback

        cursor.close()
        close_connection(conn)

    except Exception as e:
        flash(f'Dashboard error: {str(e)}', 'error')

    return render_template(
        'dashboard.html',
        stats           = stats,
        chart_labels    = chart_labels,
        chart_actual    = chart_actual,
        chart_predicted = chart_predicted,
        db_connected    = DB_CONNECTED,
    )


# ════════════════════════════════════════
#  STUDENTS
# ════════════════════════════════════════
@app.route('/students')
@login_required
def students():
    all_students = []
    try:
        all_students = get_all_students()
    except Exception as e:
        flash(f'Error loading students: {str(e)}', 'error')
    return render_template('students.html', students=all_students)


@app.route('/students/add', methods=['POST'])
@login_required
def student_add():
    try:
        name       = request.form['name'].strip()
        room_no    = request.form['room_no'].strip()
        department = request.form['department'].strip()
        join_date  = datetime.now().strftime('%Y-%m-%d')

        result = insert_student(name, room_no, department, join_date)
        if result:
            flash(f'Student "{name}" added successfully!', 'success')
        else:
            flash('Failed to add student.', 'error')
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
    return redirect(url_for('students'))


@app.route('/students/update/<int:student_id>', methods=['POST'])
@login_required
def student_update(student_id):
    try:
        name       = request.form.get('name', '').strip() or None
        room_no    = request.form.get('room_no', '').strip() or None
        department = request.form.get('department', '').strip() or None

        result = update_student(student_id, Name=name, Room_NO=room_no, Department=department)
        if result:
            flash('Student updated successfully!', 'success')
        else:
            flash('Could not update student.', 'error')
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
    return redirect(url_for('students'))


@app.route('/students/delete/<int:student_id>', methods=['POST'])
@login_required
def student_delete(student_id):
    try:
        result = delete_student(student_id)
        if result:
            flash('Student deleted successfully.', 'info')
        else:
            flash('Cannot delete — student may have attendance records.', 'error')
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
    return redirect(url_for('students'))


# ════════════════════════════════════════
#  ATTENDANCE
# ════════════════════════════════════════
@app.route('/attendance')
@login_required
def attendance():
    history       = []
    all_students  = []
    selected_date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))

    try:
        records = get_attendance_by_date(selected_date)
        if records:
            history = records
        all_students = get_all_students()
    except Exception as e:
        flash(f'Error loading attendance: {str(e)}', 'error')

    return render_template(
        'attendance.html',
        history       = history,
        students      = all_students,
        selected_date = selected_date,
    )


@app.route('/attendance/record', methods=['POST'])
@login_required
def attendance_record():
    try:
        student_id = int(request.form['student_id'])
        date       = request.form['date']
        meal_type  = request.form['meal_type']
        is_present = int(request.form.get('is_present', 1))

        result = insert_attendance(student_id, date, meal_type, is_present)
        if result:
            flash('Attendance recorded successfully!', 'success')
        else:
            flash('Could not record attendance.', 'error')
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
    return redirect(url_for('attendance'))


@app.route('/attendance/delete/<int:attendance_id>', methods=['POST'])
@login_required
def attendance_delete(attendance_id):
    try:
        result = delete_attendance(attendance_id)
        if result:
            flash('Record deleted.', 'info')
        else:
            flash('Could not delete record.', 'error')
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
    return redirect(url_for('attendance'))


# ════════════════════════════════════════
#  AI PREDICTION
# ════════════════════════════════════════
@app.route('/predict')
@login_required
def predict():
    tomorrow_pred = None
    week_pred     = []
    model_exists  = os.path.exists(MODEL_PATH)

    if model_exists:
        try:
            tomorrow_pred = predict_tomorrow()
            week_pred     = predict_next_7_days()
        except Exception as e:
            flash(f'Predict error: {str(e)}', 'error')
    else:
        flash('Model not trained yet. Please train the AI model first.', 'info')

    return render_template(
        'predict.html',
        tomorrow     = tomorrow_pred,
        week         = week_pred,
        model_exists = model_exists,
    )


# ════════════════════════════════════════
#  REPORTS
# ════════════════════════════════════════
def normalize_rows(rows):
    """Convert all dict keys to lowercase for safe Jinja2 access"""
    if not rows:
        return []
    return [{k.lower(): v for k, v in row.items()} for row in rows]

@app.route('/reports')
@login_required
def reports():
    attendance_summary = []
    meal_wise          = []
    low_attendance     = []
    above_average      = []

    try:
        attendance_summary = normalize_rows(query_1_student_attendance_summary())
    except Exception as e:
        print(f'[Reports] attendance_summary error: {e}')

    try:
        meal_wise = normalize_rows(query_2_meal_wise_attendance())
    except Exception as e:
        print(f'[Reports] meal_wise error: {e}')

    try:
        low_attendance = normalize_rows(query_6_low_attendance_students())
    except Exception as e:
        print(f'[Reports] low_attendance error: {e}')

    try:
        above_average = normalize_rows(query_3_students_above_average_attendance())
    except Exception as e:
        print(f'[Reports] above_average error: {e}')

    return render_template(
        'reports.html',
        attendance_summary = attendance_summary,
        meal_wise          = meal_wise,
        low_attendance     = low_attendance,
        above_average      = above_average,
    )


# ════════════════════════════════════════
#  TRAIN MODEL
# ════════════════════════════════════════
@app.route('/train-model', methods=['GET', 'POST'])
@login_required
def train_model_route():
    result = None
    if request.method == 'POST':
        try:
            result, error = run_train_model()
            if error:
                flash(error, 'error')
            else:
                flash('AI Model trained successfully!', 'success')
        except Exception as e:
            flash(f'Training error: {str(e)}', 'error')
    return render_template('train_model.html', result=result)

app.add_url_rule('/train-model', endpoint='train_model', view_func=train_model_route)


# ════════════════════════════════════════
#  SYSTEM STATUS
# ════════════════════════════════════════
@app.route('/system-status')
@login_required
def system_status():
    status_info = {
        'db_connected'    : False,
        'total_students'  : 0,
        'total_attendance': 0,
        'model_trained'   : os.path.exists(MODEL_PATH),
        'python_version'  : sys.version.split(' ')[0],
        'date_range'      : None,
        'departments'     : [],
        'recent_meals'    : [],
        'train_records'   : 0,
    }

    try:
        conn   = create_connection()
        cursor = conn.cursor()
        status_info['db_connected'] = True

        cursor.execute("SELECT COUNT(*) FROM students")
        status_info['total_students'] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM daily_attendance")
        status_info['total_attendance'] = cursor.fetchone()[0]

        cursor.execute("""
            SELECT MIN(date), MAX(date), DATEDIFF(MAX(date), MIN(date))+1
            FROM daily_attendance
        """)
        row = cursor.fetchone()
        if row and row[0]:
            status_info['date_range'] = {
                'min': str(row[0]), 'max': str(row[1]), 'days': row[2]
            }

        cursor.execute("""
            SELECT department, COUNT(*) as cnt
            FROM students GROUP BY department ORDER BY cnt DESC LIMIT 5
        """)
        status_info['departments'] = cursor.fetchall()

        cursor.execute("""
            SELECT date, meal_type, total_present
            FROM daily_meal_summary
            ORDER BY date DESC LIMIT 6
        """)
        status_info['recent_meals'] = cursor.fetchall()

        cursor.close()
        close_connection(conn)

        # Training data size
        train_path = os.path.join(PROJECT_ROOT, 'data', 'train_data.csv')
        if os.path.exists(train_path):
            df = pd.read_csv(train_path)
            status_info['train_records'] = len(df)

    except Exception as e:
        flash(f'Status error: {str(e)}', 'error')

    return render_template('system_status.html', status=status_info)


# ════════════════════════════════════════
#  RUN
# ════════════════════════════════════════
if __name__ == '__main__':
    # Local machine only. Set FLASK_DEBUG=1 to turn on the debugger and auto-reload.
    debug = os.environ.get('FLASK_DEBUG', '').strip().lower() in ('1', 'true')
    app.run(debug=debug, host='127.0.0.1', port=5000)
