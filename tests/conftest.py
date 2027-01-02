"""
Shared test setup.

The tests use their own database, smart_hostel_pytest. It is created from schema.sql and
dropped at the end. The real database, data files and trained model are never changed.
Tests that need MySQL are skipped if it is not available.
"""
import os
import re
import sys
import types
from datetime import date

import mysql.connector
import pytest
from werkzeug.security import generate_password_hash

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST_DB = 'smart_hostel_pytest'
PASSWORD = 'password-for-tests'

# This must run before the app is imported, because the app reads its settings on import.
try:
    from core import config
    SERVER = {key: value for key, value in config.DB_CONFIG.items() if key != 'database'}
    assert config.DB_CONFIG['database'] != TEST_DB, f'{TEST_DB} is reserved for the tests'
except ImportError:  # a fresh clone without core/config.py
    config = types.ModuleType('core.config')
    sys.modules['core.config'] = config
    SERVER = {'host': 'localhost', 'user': 'root', 'password': ''}

config.DB_CONFIG = {**SERVER, 'database': TEST_DB}
config.SECRET_KEY = 'key-for-tests'
config.ADMIN_USERNAME = 'admin'
config.ADMIN_PASSWORD_HASH = generate_password_hash(PASSWORD)

import app as web  # noqa: E402
from core import data_to_pandas  # noqa: E402
from ml import feature_engineering, prepare_data, train_model  # noqa: E402


@pytest.fixture(autouse=True)
def safe_files(tmp_path, monkeypatch):
    """Send everything that training writes to a temporary folder."""
    monkeypatch.setattr(data_to_pandas, 'OUTPUT_PATH', str(tmp_path / 'attendance_summary.csv'))
    for module in (feature_engineering, prepare_data, train_model):
        monkeypatch.setattr(module, 'DATA_DIR', str(tmp_path))
    monkeypatch.setattr(train_model, 'MODEL_PATH', str(tmp_path / 'model.pkl'))
    monkeypatch.setattr(train_model, 'METRICS_PATH', str(tmp_path / 'metrics.json'))
    return tmp_path


@pytest.fixture(scope='session')
def database():
    """Create the test database once. Gives a cursor that saves every change directly."""
    try:
        connection = mysql.connector.connect(**SERVER, autocommit=True)
    except mysql.connector.Error as error:
        pytest.skip(f'MySQL is not available: {error.msg}')
    cursor = connection.cursor()
    cursor.execute(f'DROP DATABASE IF EXISTS {TEST_DB}')  # left over from a stopped run
    with open(os.path.join(ROOT, 'schema.sql'), encoding='utf-8') as file:
        schema = re.sub(r'--.*', '', file.read()).replace('smart_hostel_db', TEST_DB)
    for statement in schema.split(';'):
        if statement.strip():
            cursor.execute(statement)
    yield cursor
    cursor.execute(f'DROP DATABASE {TEST_DB}')
    connection.close()


@pytest.fixture
def db(database):
    """Empty tables with three students, IDs 1 to 3. Returns a function that runs SQL."""
    for table in ('daily_attendance', 'daily_meal_summary', 'special_events', 'weekly_menu', 'menu_items', 'students'):
        database.execute(f'DELETE FROM {table}')
    database.executemany(
        'INSERT INTO students (Student_ID, Name, Room_NO, Department, Join_Date) VALUES (%s, %s, %s, %s, %s)',
        [(i, f'Student {i}', f'A-10{i}', 'CSE', '2020-01-01') for i in (1, 2, 3)])

    def run(query, values=()):
        database.execute(query, values)
        return database.fetchall() if database.with_rows else None
    return run


@pytest.fixture
def visitor():
    """A browser that is not logged in."""
    return web.app.test_client()


@pytest.fixture
def admin(visitor):
    """A logged-in browser. admin.send(url, field=value) posts a form like the real page does."""
    with visitor.session_transaction() as session:
        session['username'] = 'admin'

    def send(url, **fields):
        token = csrf_token(visitor.get('/train-model').text)
        return visitor.post(url, data={'csrf_token': token, **fields}, follow_redirects=True).text
    visitor.send = send
    return visitor


@pytest.fixture
def no_mysql(monkeypatch):
    """Act as if MySQL is not running."""
    def refuse(**_):
        raise mysql.connector.Error('MySQL is not running')
    monkeypatch.setattr(mysql.connector, 'connect', refuse)


def csrf_token(page):
    return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page).group(1)


TODAY = date.today().isoformat()
