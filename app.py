"""
═══════════════════════════════════════════════════════════════
  SMART HOSTEL AI — FLASK WEB APPLICATION
  Author : AR Rahman Iftekhar Shovon
  Project: SmartHostel AI, Meal Demand Forecasting & Kitchen Planning System
═══════════════════════════════════════════════════════════════
"""

from flask import Flask, Response, abort, render_template, request, redirect, url_for, session, flash
from flask_wtf.csrf import CSRFError, CSRFProtect
from functools import wraps
from datetime import datetime, timedelta
import csv
import io
import sys
import os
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
        count_students,
        get_holidays,
        get_student_by_id,
        update_student,
        delete_student,
        insert_attendance,
        get_attendance_by_date,
        delete_attendance,
        get_meal_attendance,
        save_meal_attendance,
    )
    from core.advanced_queries import (
        query_1_student_attendance_summary,
        query_2_meal_wise_attendance,
        query_3_students_above_average_attendance,
        query_6_low_attendance_students,
        LOW_ATTENDANCE_LIMIT,
    )
except Exception as e:
    print(f"[WARNING] Core modules error: {e}")


from core.food_records import (
    MAX_KG, compare_with_forecast, delete_food_record, get_food_record, get_food_records, read_weights, save_food_record
)
from core.menu_operations import (
    DAYS, add_menu_item, delete_menu_item, food_needed, get_menu_items, get_weekly_menu, set_meal, update_menu_item
)
from core.validation import STUDENT_LIMITS, clean_student_field, parse_attendance_date, parse_date
from ml.forecasting import MEAL_TYPES, MODEL_PATH, load_metrics, load_model, predict_meal, predict_next_days, predict_tomorrow
from ml.pipeline import ExportError, retrain


# ════════════════════════════════════════
#  PATHS
# ════════════════════════════════════════

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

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

# Every POST must carry the token from our own page, so another website cannot
# change data through a logged-in browser. The token lasts as long as the login.
app.config['WTF_CSRF_TIME_LIMIT'] = None
CSRFProtect(app)


@app.errorhandler(CSRFError)
def handle_csrf_error(error):
    flash('Nothing was changed, because the page was out of date. Please try again.', 'error')
    return redirect(url_for('dashboard' if 'username' in session else 'login'))


@app.errorhandler(404)
@app.errorhandler(405)
def handle_missing_page(error):
    return render_template('error.html', icon='signpost-split', title='Page not found',
                           message='This page does not exist. The link may be old or mistyped.'), error.code


@app.errorhandler(500)
def handle_server_error(error):
    return render_template('error.html', icon='exclamation-triangle', title='Something went wrong',
                           message='The page could not be shown. Go back and try again.'), 500


@app.context_processor
def add_metrics():
    """Every page shows the measured results of the current model."""
    return {'metrics': load_metrics()}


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


def attendance_pattern():
    """Average share of students who eat, by weekday and on holidays. None if there is no data."""
    try:
        df = pd.read_csv(os.path.join(PROJECT_ROOT, 'data', 'attendance_features.csv'))
        normal = df[df['is_holiday'] == 0].groupby('day_of_week')['attendance_rate'].mean()
        weekend = set(df.loc[df['is_weekend'] == 1, 'day_of_week'])

        def bar(name, rate, kind):
            return {'name': name, 'percent': round(rate * 100), 'out_of_ten': round(rate * 10), 'kind': kind}

        # Working days first, then the weekend, so the difference is easy to see
        days = [d for d in DAYS if d in normal.index and d not in weekend] + [d for d in reversed(DAYS) if d in weekend]
        bars = [bar(day, normal[day], 'weekend' if day in weekend else 'weekday') for day in days]
        holiday = df.loc[df['is_holiday'] == 1, 'attendance_rate']
        if len(holiday):
            bars.append(bar('Public holiday', holiday.mean(), 'holiday'))
        return bars
    except (OSError, KeyError, ValueError) as e:
        print(f"Attendance pattern error: {e}")
        return None


@app.route('/how-it-works')
def how_it_works():
    """Public page that explains the system in plain language."""
    return render_template('how_it_works.html', pattern=attendance_pattern())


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
        'today_recorded'  : False,
        'wastage_kg'      : None,
        'wastage_share'   : None,
        'attendance_rate' : 0.0,
    }
    tomorrow        = None
    menu            = None
    cooking_list    = []
    chart_labels    = []
    chart_actual    = []
    chart_predicted = []

    conn = create_connection()
    if not conn:
        return render_template('dashboard.html', load_failed=True)

    try:
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM students")
        stats['total_students'] = cursor.fetchone()[0]

        today = datetime.now().strftime('%Y-%m-%d')
        cursor.execute("""
            SELECT COUNT(DISTINCT CASE WHEN Is_Present = 1 THEN Student_ID END), COUNT(*)
            FROM daily_attendance
            WHERE Date = %s
        """, (today,))
        stats['present_today'], records_today = cursor.fetchone()
        stats['today_recorded'] = records_today > 0

        if stats['total_students'] > 0:
            stats['attendance_rate'] = round(
                (stats['present_today'] / stats['total_students']) * 100, 1
            )

        # Average wastage per day over the last 7 days that have food records
        cursor.execute("""
            SELECT AVG(wasted), SUM(wasted) / NULLIF(SUM(prepared), 0) * 100
            FROM (
                SELECT SUM(Wastage_Kg) AS wasted, SUM(Food_Prepared_Kg) AS prepared
                FROM daily_meal_summary
                WHERE Wastage_Kg IS NOT NULL
                GROUP BY Date
                ORDER BY Date DESC
                LIMIT 7
            ) recent_days
        """)
        wasted, share = cursor.fetchone()
        if wasted is not None:
            stats['wastage_kg'] = round(float(wasted), 1)
        if share is not None:
            stats['wastage_share'] = round(float(share))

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

        # Forecast for tomorrow, and the predicted line of the chart
        model = load_model()
        if model:
            holidays = get_holidays()
            tomorrow = predict_tomorrow(model, stats['total_students'], holidays)
            menu     = get_weekly_menu()
            if menu is not None:
                cooking_list = [(meal, food_needed([meal], menu)) for meal in tomorrow['meals']]
            for label in chart_labels:
                pred = predict_meal(model, label, 'Lunch', stats['total_students'], holidays)
                chart_predicted.append(pred['prediction'])

        cursor.close()
        close_connection(conn)

    except Exception as e:
        flash(f'Dashboard error: {str(e)}', 'error')

    return render_template(
        'dashboard.html',
        stats           = stats,
        tomorrow        = tomorrow,
        cooking_list    = cooking_list,
        total_students  = stats['total_students'],
        menu_loaded     = menu is not None,
        chart_labels    = chart_labels,
        chart_actual    = chart_actual,
        chart_predicted = chart_predicted,
        db_connected    = True,
    )


# ════════════════════════════════════════
#  STUDENTS
# ════════════════════════════════════════
def read_student_form():
    """Return (name, room_no, department). Raises ValueError with a clear message."""
    return (
        clean_student_field('name', request.form.get('name', '')),
        clean_student_field('room number', request.form.get('room_no', '')),
        clean_student_field('department', request.form.get('department', '')),
    )


@app.route('/students')
@login_required
def students():
    all_students = get_all_students()
    return render_template(
        'students.html',
        students    = all_students,
        load_failed = all_students is None,
        limits      = STUDENT_LIMITS,
    )


@app.route('/students/add', methods=['POST'])
@login_required
def student_add():
    try:
        name, room_no, department = read_student_form()
        join_date = datetime.now().strftime('%Y-%m-%d')

        result = insert_student(name, room_no, department, join_date)
        if result:
            flash(f'Student "{name}" added successfully!', 'success')
        else:
            flash('The student was not added. Check the database and try again.', 'error')
    except ValueError as e:
        flash(str(e), 'error')
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
    return redirect(url_for('students'))


@app.route('/students/update/<int:student_id>', methods=['POST'])
@login_required
def student_update(student_id):
    try:
        name, room_no, department = read_student_form()
        result = update_student(student_id, Name=name, Room_NO=room_no, Department=department)
        if result:
            flash('Student updated successfully!', 'success')
        else:
            flash('The student was not updated. Check the database and try again.', 'error')
    except ValueError as e:
        flash(str(e), 'error')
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
            flash('The student was not deleted. Check the database and try again.', 'error')
    except ValueError as e:
        flash(str(e), 'error')
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
    return redirect(url_for('students'))


# ════════════════════════════════════════
#  WEEKLY MENU
# ════════════════════════════════════════
MAX_AMOUNT = {'g': 2000, 'piece': 20}  # per student, catches typing mistakes


def read_item_form():
    """Return (name, unit, amount) from the food item form. Raises ValueError with a clear message."""
    name = ' '.join(request.form.get('name', '').split())
    unit = request.form.get('unit', '')
    if not name or len(name) > 60:
        raise ValueError('Enter a food name of up to 60 characters.')
    if unit not in MAX_AMOUNT:
        raise ValueError('Choose grams or pieces.')
    try:
        amount = round(float(request.form.get('amount', '')), 2)
    except ValueError:
        raise ValueError('Enter the amount as a number.') from None
    if not 0 < amount <= MAX_AMOUNT[unit]:
        unit_name = 'grams' if unit == 'g' else 'pieces'
        raise ValueError(f'The amount must be more than 0 and at most {MAX_AMOUNT[unit]} {unit_name} per student.')
    return name, unit, amount


def find_menu_item(**match):
    """Find one food item by Item_ID or Name (upper or lower case). Returns None if there is none."""
    for item in get_menu_items() or []:
        if all(str(item[key]).lower() == str(value).lower() for key, value in match.items()):
            return item
    return None


@app.route('/menu')
@login_required
def weekly_menu():
    return render_template(
        'menu.html',
        menu  = get_weekly_menu(),
        items = get_menu_items(),
        days  = DAYS,
        meals = MEAL_TYPES,
        today = datetime.now().strftime('%A'),
        max_amount = MAX_AMOUNT,
    )


@app.route('/menu/meal', methods=['POST'])
@login_required
def menu_meal_update():
    day      = request.form.get('day')
    meal     = request.form.get('meal')
    item_ids = list(dict.fromkeys(request.form.getlist('item_id', type=int)))

    if day not in DAYS or meal not in MEAL_TYPES:
        flash('Choose a day and a meal from the menu.', 'error')
    elif set_meal(day, meal, item_ids):
        flash(f'{day} {meal.lower()} saved.', 'success')
    else:
        flash(f'{day} {meal.lower()} was not saved. Reload the page and try again.', 'error')
    return redirect(url_for('weekly_menu'))


@app.route('/menu/items/add', methods=['POST'])
@login_required
def menu_item_add():
    try:
        name, unit, amount = read_item_form()
        if find_menu_item(Name=name):
            flash(f'"{name}" is already in the list. Edit that one instead.', 'error')
        elif add_menu_item(name, unit, amount):
            flash(f'"{name}" added. You can now put it on the menu.', 'success')
        else:
            flash(f'"{name}" was not added. Check the database and try again.', 'error')
    except ValueError as e:
        flash(str(e), 'error')
    return redirect(url_for('weekly_menu'))


@app.route('/menu/items/update/<int:item_id>', methods=['POST'])
@login_required
def menu_item_update(item_id):
    try:
        name, unit, amount = read_item_form()
        same_name = find_menu_item(Name=name)
        if not find_menu_item(Item_ID=item_id):
            flash('This food item no longer exists.', 'error')
        elif same_name and same_name['Item_ID'] != item_id:
            flash(f'Another food item is already called "{name}".', 'error')
        elif update_menu_item(item_id, name, unit, amount):
            flash(f'"{name}" saved.', 'success')
        else:
            flash(f'"{name}" was not saved. Check the database and try again.', 'error')
    except ValueError as e:
        flash(str(e), 'error')
    return redirect(url_for('weekly_menu'))


@app.route('/menu/items/delete/<int:item_id>', methods=['POST'])
@login_required
def menu_item_delete(item_id):
    item = find_menu_item(Item_ID=item_id)
    if not item:
        flash('This food item no longer exists.', 'error')
    elif item['Times_Used']:
        flash(f'"{item["Name"]}" is used in {item["Times_Used"]} meal(s). Take it off the menu first.', 'error')
    elif delete_menu_item(item_id):
        flash(f'"{item["Name"]}" deleted.', 'success')
    else:
        flash(f'"{item["Name"]}" was not deleted. Check the database and try again.', 'error')
    return redirect(url_for('weekly_menu'))


# ════════════════════════════════════════
#  ATTENDANCE
# ════════════════════════════════════════
def current_meal():
    """The meal that is most likely being recorded now."""
    hour = datetime.now().hour
    return 'Breakfast' if hour < 11 else 'Lunch' if hour < 17 else 'Dinner'


def read_attendance_form():
    """Return (student_id, date, meal_type, is_present). Raises ValueError with a clear message."""
    student_id = request.form.get('student_id', type=int)
    meal_type  = request.form.get('meal_type')
    is_present = request.form.get('is_present')
    date       = parse_attendance_date(request.form.get('date', ''))

    if meal_type not in MEAL_TYPES:
        raise ValueError('Choose breakfast, lunch or dinner.')
    if is_present not in ('0', '1'):
        raise ValueError('Choose present or absent.')
    if student_id is None:
        raise ValueError('Choose a student from the list.')
    return student_id, date, meal_type, int(is_present)


def redirect_to_attendance():
    """Return to the date of the submitted form, or to today if that date is not valid."""
    try:
        date = parse_date(request.form.get('date', ''))
    except ValueError:
        date = None
    return redirect(url_for('attendance', date=date))


@app.route('/attendance')
@login_required
def attendance():
    today         = datetime.now().strftime('%Y-%m-%d')
    selected_date = request.args.get('date', today)

    try:
        selected_date = datetime.strptime(selected_date, '%Y-%m-%d').strftime('%Y-%m-%d')
    except ValueError:
        flash('That date is not valid, so today is shown.', 'error')
        selected_date = today

    history      = get_attendance_by_date(selected_date)
    all_students = get_all_students()

    return render_template(
        'attendance.html',
        history       = history,
        students      = all_students,
        load_failed   = history is None or all_students is None,
        selected_date = selected_date,
        today         = today,
    )


@app.route('/attendance/meal')
@login_required
def meal_attendance():
    """One page to record a whole meal: every student with a tick box."""
    now  = datetime.now()
    meal = request.args.get('meal')
    if meal not in MEAL_TYPES:
        meal = current_meal()
    try:
        date = parse_attendance_date(request.args.get('date') or now.strftime('%Y-%m-%d'))
    except ValueError as e:
        flash(f'{e} Today is shown.', 'error')
        date = now.strftime('%Y-%m-%d')

    return render_template(
        'meal_attendance.html',
        students = get_meal_attendance(date, meal),
        date     = date,
        meal     = meal,
        meals    = MEAL_TYPES,
        today    = now.strftime('%Y-%m-%d'),
    )


@app.route('/attendance/meal', methods=['POST'])
@login_required
def meal_attendance_save():
    meal    = request.form.get('meal')
    listed  = request.form.getlist('student_id', type=int)  # everyone who was on the page
    present = set(request.form.getlist('present', type=int))
    try:
        date = parse_attendance_date(request.form.get('date', ''))
        if meal not in MEAL_TYPES:
            raise ValueError('Choose breakfast, lunch or dinner.')
        if not listed:
            raise ValueError('There are no students to record.')
        if save_meal_attendance(date, meal, {student: student in present for student in listed}):
            ate = len(present.intersection(listed))
            flash(f'{meal} on {date} saved: {ate} ate, {len(set(listed)) - ate} did not.', 'success')
            return redirect(url_for('attendance', date=date))
        flash('The meal was not saved. Check the database and try again.', 'error')
    except ValueError as e:
        flash(str(e), 'error')
    return redirect(url_for('meal_attendance', date=request.form.get('date'), meal=meal))


@app.route('/attendance/record', methods=['POST'])
@login_required
def attendance_record():
    try:
        result = insert_attendance(*read_attendance_form())
        if result:
            flash('Attendance recorded successfully!', 'success')
        else:
            flash('The attendance was not recorded. Check the database and try again.', 'error')
    except ValueError as e:
        flash(str(e), 'error')
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
    return redirect_to_attendance()


@app.route('/attendance/delete/<int:attendance_id>', methods=['POST'])
@login_required
def attendance_delete(attendance_id):
    try:
        result = delete_attendance(attendance_id)
        if result:
            flash('Record deleted.', 'info')
        else:
            flash('The record was not deleted. Check the database and try again.', 'error')
    except ValueError as e:
        flash(str(e), 'error')
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
    return redirect_to_attendance()


# ════════════════════════════════════════
#  FOOD WASTAGE
# ════════════════════════════════════════
def read_food_meal(source):
    """Return (date, meal) from a form or a link. Raises ValueError with a clear message."""
    date = parse_attendance_date(source.get('date', ''), 'Food')
    if source.get('meal') not in MEAL_TYPES:
        raise ValueError('Choose breakfast, lunch or dinner.')
    return date, source['meal']


def add_forecasts(records):
    """Add 'forecast' (students) and 'compared' to each record. Returns False without a forecast."""
    model, total_students = load_model(), count_students()
    if not model or not total_students:
        return False
    holidays = get_holidays()
    for record in records:
        # A forecast saved before the meal is the fairest one. Otherwise ask the current model.
        forecast = record['Predicted_Students']
        if forecast is None:
            forecast = predict_meal(model, str(record['Date']), record['Meal_Type'], total_students, holidays)['prediction']
        record['forecast'] = forecast
        record['compared'] = compare_with_forecast(record, forecast)
    return True


def sum_food(records):
    """Totals for the cards at the top of the Food Wastage page."""
    compared = [r for r in records if r.get('compared')]
    cooked   = float(sum(r['Food_Prepared_Kg'] for r in records))
    left     = float(sum(r['Wastage_Kg'] for r in records))
    return {
        'days'         : len({r['Date'] for r in records}),
        'left'         : left,
        'left_percent' : round(left / cooked * 100) if cooked else 0,
        'compared'     : len(compared),
        'compared_left': float(sum(r['Wastage_Kg'] for r in compared)),
        'forecast_left': sum(r['compared']['left'] for r in compared),
        'short_meals'  : sum(r['compared']['short'] >= 0.05 for r in compared),
        'short_kg'     : sum(r['compared']['short'] for r in compared),
    }


@app.route('/wastage')
@login_required
def wastage():
    today   = datetime.now().strftime('%Y-%m-%d')
    date, meal, editing = today, current_meal(), None
    if 'date' in request.args:  # a link to one meal, to correct it
        try:
            date, meal = read_food_meal(request.args)
            editing = (get_food_record(date, meal) or [None])[0]
        except ValueError as e:
            flash(str(e), 'error')

    records      = get_food_records()
    has_forecast = False
    try:
        has_forecast = bool(records) and add_forecasts(records)
    except Exception as e:
        print(f"Wastage forecast error: {e}")

    return render_template(
        'wastage.html',
        records      = records,
        totals       = sum_food(records or []),
        has_forecast = has_forecast,
        editing      = editing,
        date         = date,
        meal         = meal,
        meals        = MEAL_TYPES,
        today        = today,
        max_kg       = MAX_KG,
    )


@app.route('/wastage/save', methods=['POST'])
@login_required
def wastage_save():
    try:
        date, meal = read_food_meal(request.form)
    except ValueError as e:
        flash(str(e), 'error')
        return redirect(url_for('wastage'))

    try:
        cooked, left = read_weights(request.form.get('cooked', ''), request.form.get('left', ''))
        existing = get_food_record(date, meal)
        if existing and 'replace' not in request.form:
            flash(f'{meal} on {date} already has weights, so nothing was changed. Correct them here.', 'info')
        elif existing is not None and save_food_record(date, meal, cooked, left):
            flash(f'{meal} on {date} saved: {cooked:g} kg cooked, {left:g} kg left over.', 'success')
            return redirect(url_for('wastage'))
        else:
            flash('The weights were not saved. Check the database and try again.', 'error')
    except ValueError as e:
        flash(str(e), 'error')
    return redirect(url_for('wastage', date=date, meal=meal))


@app.route('/wastage/delete', methods=['POST'])
@login_required
def wastage_delete():
    try:
        date, meal = read_food_meal(request.form)
        if delete_food_record(date, meal):
            flash(f'The weights of {meal.lower()} on {date} were deleted.', 'info')
        else:
            flash('The weights were not deleted. Check the database and try again.', 'error')
    except ValueError as e:
        flash(str(e), 'error')
    return redirect(url_for('wastage'))


# ════════════════════════════════════════
#  AI PREDICTION
# ════════════════════════════════════════
@app.route('/predict')
@login_required
def predict():
    week           = []
    cooking_list   = []
    total_students = None
    weekly_food    = []
    menu           = None
    model_exists   = os.path.exists(MODEL_PATH)

    if model_exists:
        try:
            total_students = count_students()
            if total_students is None:
                flash('Could not read the number of students, so no forecast is available.', 'error')
            else:
                model, holidays = load_model(), get_holidays()
                forecasts = {meal: predict_next_days(model, meal, total_students, holidays) for meal in MEAL_TYPES}
                for meals in zip(*forecasts.values()):
                    date = datetime.strptime(meals[0]['date'], '%Y-%m-%d')
                    week.append({
                        'day'       : meals[0]['day'],
                        'date'      : f'{date.day} {date:%b}',
                        'is_weekend': meals[0]['is_weekend'],
                        'is_holiday': meals[0]['is_holiday'],
                        'meals'     : [(meal['meal_type'], meal['prediction']) for meal in meals],
                        'total'     : sum(meal['prediction'] for meal in meals),
                    })
                menu = get_weekly_menu()
                if menu is not None:
                    cooking_list = [(days[0], food_needed(days[:1], menu)) for days in forecasts.values()]
                    weekly_food  = food_needed([day for days in forecasts.values() for day in days], menu)
        except Exception as e:
            flash(f'Predict error: {str(e)}', 'error')
    else:
        flash('Model not trained yet. Please train the AI model first.', 'info')

    return render_template(
        'predict.html',
        tomorrow       = week[0] if week else None,
        week           = week,
        cooking_list   = cooking_list,
        total_students = total_students,
        weekly_food    = weekly_food,
        menu_loaded    = menu is not None,
        model_exists   = model_exists,
    )


# ════════════════════════════════════════
#  REPORTS
# ════════════════════════════════════════
def normalize_rows(rows):
    """Convert all dict keys to lowercase for safe Jinja2 access. None (a failed query) stays None."""
    if rows is None:
        return None
    return [{k.lower(): v for k, v in row.items()} for row in rows]

@app.route('/reports')
@login_required
def reports():
    attendance_summary = normalize_rows(query_1_student_attendance_summary())
    meal_wise          = normalize_rows(query_2_meal_wise_attendance())
    low_attendance     = normalize_rows(query_6_low_attendance_students())
    above_average      = normalize_rows(query_3_students_above_average_attendance())

    return render_template(
        'reports.html',
        attendance_summary = attendance_summary,
        meal_wise          = meal_wise,
        low_attendance     = low_attendance,
        above_average      = above_average,
        low_limit          = LOW_ATTENDANCE_LIMIT,
        load_failed        = None in (attendance_summary, meal_wise, low_attendance, above_average),
    )


# The reports that can be downloaded: the query, then the title and content of each column
STUDENT_COLUMNS = {
    'Student ID': lambda r: r['student_id'],
    'Name'      : lambda r: r['name'],
    'Department': lambda r: r['department'],
}
CSV_REPORTS = {
    'attendance-summary': (query_1_student_attendance_summary, {
        **STUDENT_COLUMNS,
        'Total meals' : lambda r: r['total_meals_attended'],
        'Meals eaten' : lambda r: r['meals_present'],
        'Meals missed': lambda r: r['meals_absent'],
        'Rate (%)'    : lambda r: round(r['meals_present'] / r['total_meals_attended'] * 100, 1),
    }),
    'meals': (query_2_meal_wise_attendance, {
        'Meal'          : lambda r: r['meal_type'],
        'Students'      : lambda r: r['unique_students'],
        'Meals marked'  : lambda r: r['total_records'],
        'Meals eaten'   : lambda r: r['total_present'],
        'Attendance (%)': lambda r: round(r['attendance_percentage'], 1),
    }),
    'low-attendance': (query_6_low_attendance_students, {
        **STUDENT_COLUMNS,
        'Total meals': lambda r: r['total_meals'],
        'Meals eaten': lambda r: r['attended'],
        'Rate (%)'   : lambda r: round(r['attendance_rate'], 1),
    }),
    'above-average': (query_3_students_above_average_attendance, {
        **STUDENT_COLUMNS,
        'Meals eaten': lambda r: r['total_attendance'],
    }),
}


def csv_cell(value):
    """Stop a spreadsheet from running text such as "=1+1" in a name as a formula."""
    if isinstance(value, str) and value.startswith(('=', '+', '-', '@', '\t', '\r')):
        return "'" + value
    return value


@app.route('/reports/<name>.csv')
@login_required
def report_csv(name):
    if name not in CSV_REPORTS:
        abort(404)
    read_rows, columns = CSV_REPORTS[name]
    rows = normalize_rows(read_rows())
    if rows is None:
        flash('The report was not downloaded. Check that MySQL is running and try again.', 'error')
        return redirect(url_for('reports'))

    text = io.StringIO()
    writer = csv.writer(text)
    writer.writerow(columns)
    writer.writerows([csv_cell(content(row)) for content in columns.values()] for row in rows)
    filename = f'{name}-{datetime.now():%Y-%m-%d}.csv'
    # utf-8-sig adds a mark that Excel needs to show Bangla names correctly
    return Response(text.getvalue().encode('utf-8-sig'), mimetype='text/csv',
                    headers={'Content-Disposition': f'attachment; filename="{filename}"'})


# ════════════════════════════════════════
#  TRAIN MODEL
# ════════════════════════════════════════
@app.route('/train-model', methods=['GET', 'POST'])
@login_required
def train_model_route():
    result = None
    if request.method == 'POST':
        try:
            result = retrain()
            flash('AI Model trained successfully!', 'success')
        except ExportError as e:
            flash(f'{e} The current model was kept.', 'error')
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

    conn = create_connection()
    if not conn:
        flash('The database did not answer. Check that MySQL is running, then reload this page.', 'error')
        return render_template('system_status.html', status=status_info)

    try:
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
            FROM students GROUP BY department ORDER BY cnt DESC
        """)
        status_info['departments'] = cursor.fetchall()

        cursor.execute("""
            SELECT date, meal_type, SUM(is_present)
            FROM daily_attendance
            GROUP BY date, meal_type
            ORDER BY date DESC, meal_type DESC LIMIT 6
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
