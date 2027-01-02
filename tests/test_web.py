"""Pages, login and forms of the web app."""
import re
from datetime import date, timedelta

import pytest

from conftest import PASSWORD, TODAY, csrf_token

PRIVATE_PAGES = ['/dashboard', '/students', '/attendance', '/attendance/meal', '/menu', '/wastage',
                 '/predict', '/reports', '/train-model', '/system-status']


# ── Pages and login ──

@pytest.mark.parametrize('url', ['/', '/login', '/how-it-works'])
def test_public_pages_open_without_login(visitor, url):
    assert visitor.get(url).status_code == 200


@pytest.mark.parametrize('url', PRIVATE_PAGES)
def test_private_pages_need_login(visitor, url):
    response = visitor.get(url)
    assert response.status_code == 302 and response.headers['Location'] == '/login'


@pytest.mark.parametrize('url', PRIVATE_PAGES)
def test_private_pages_open_after_login(db, admin, url):
    response = admin.get(url)
    assert response.status_code == 200 and 'flash-error' not in response.text


@pytest.mark.parametrize('url, popups', [
    ('/students', ['addModal', 'editModal', 'deleteModal']),
    ('/attendance', ['recordModal']),
])
def test_popups_are_announced_as_dialogs(db, admin, url, popups):
    html = admin.get(url).text
    for popup in popups:
        tag = re.search(f'<div [^>]*id="{popup}"[^>]*>', html).group()
        assert 'dialog"' in tag and 'aria-modal="true"' in tag
        assert f'aria-labelledby="{popup}Title"' in tag and f'id="{popup}Title"' in html


@pytest.mark.parametrize('url', ['/login'] + PRIVATE_PAGES)
def test_every_form_field_has_a_label(db, admin, visitor, url):
    html = (visitor if url == '/login' else admin).get(url).text
    labels = set(re.findall(r'<label[^>]* for="([^"]+)"', html))
    html = re.sub(r'<label[^>]*>(?:(?!</label>).)*</label>', '', html, flags=re.S)  # a label around its field is fine
    for field in re.findall(r'<(?:input|select|textarea)\b[^>]*>', html):
        field_id = re.search(r'\bid="([^"]+)"', field)
        assert ('type="hidden"' in field or 'aria-label="' in field
                or (field_id and field_id.group(1) in labels)), field


@pytest.mark.parametrize('url', PRIVATE_PAGES)
def test_only_pages_with_charts_load_chart_js(db, admin, url):
    has_charts = url in ('/dashboard', '/predict', '/reports')
    assert ('/chart.js@' in admin.get(url).text) == has_charts


def test_unknown_page_gives_404(visitor):
    assert visitor.get('/no-such-page').status_code == 404


@pytest.mark.parametrize('username, password, page', [
    ('admin', PASSWORD, '/dashboard'),
    ('admin', 'wrong', None),
    ('someone', PASSWORD, None),
    ('', '', None),
])
def test_login(visitor, username, password, page):
    token = csrf_token(visitor.get('/login').text)
    response = visitor.post('/login', data={'csrf_token': token, 'username': username, 'password': password})
    assert response.headers.get('Location') == page


def test_logout(admin):
    admin.get('/logout')
    assert admin.get('/dashboard').status_code == 302


def test_form_without_token_changes_nothing(db, admin):
    admin.post('/students/add', data={'name': 'Attacker', 'room_no': 'X', 'department': 'X'})
    assert db('SELECT COUNT(*) FROM students') == [(3,)]


@pytest.mark.parametrize('url', ['/dashboard', '/students', '/attendance', '/attendance/meal', '/reports', '/wastage'])
def test_pages_say_when_the_database_is_down(admin, no_mysql, url):
    response = admin.get(url)
    assert response.status_code == 200 and 'could not be loaded' in response.text


# ── Students ──

def test_add_edit_and_delete_a_student(db, admin):
    assert 'added successfully' in admin.send('/students/add', name='Karim', room_no='B-201', department='EEE')
    (student_id,), = db("SELECT Student_ID FROM students WHERE Name = 'Karim'")

    admin.send(f'/students/update/{student_id}', name='Karim Ali', room_no='B-202', department='EEE')
    assert db('SELECT Name, Room_NO FROM students WHERE Student_ID = %s', (student_id,)) == [('Karim Ali', 'B-202')]

    admin.send(f'/students/delete/{student_id}')
    assert db('SELECT COUNT(*) FROM students') == [(3,)]


def test_student_without_a_name_is_refused(db, admin):
    assert 'Enter the name' in admin.send('/students/add', name=' ', room_no='B-201', department='EEE')
    assert db('SELECT COUNT(*) FROM students') == [(3,)]


def test_student_with_attendance_cannot_be_deleted(db, admin):
    record(admin)
    assert 'cannot be deleted' in admin.send('/students/delete/1')
    assert db('SELECT COUNT(*) FROM students') == [(3,)]


def test_html_in_a_name_is_shown_as_text(db, admin):
    page = admin.send('/students/add', name='<script>alert(1)</script>', room_no='B-201', department='EEE')
    assert '<script>alert(1)</script>' not in page


# ── Attendance ──

def record(admin, **changes):
    fields = {'student_id': '1', 'date': TODAY, 'meal_type': 'Lunch', 'is_present': '1', **changes}
    return admin.send('/attendance/record', **fields)


def summary(db, meal='Lunch'):
    return db('SELECT Total_Present FROM daily_meal_summary WHERE Date = %s AND Meal_Type = %s', (TODAY, meal))


def test_record_and_delete_attendance(db, admin):
    assert 'recorded successfully' in record(admin)
    assert summary(db) == [(1,)]

    (attendance_id,), = db('SELECT Attendance_ID FROM daily_attendance')
    admin.send(f'/attendance/delete/{attendance_id}', date=TODAY)
    assert db('SELECT COUNT(*) FROM daily_attendance') == [(0,)]
    assert summary(db) == []


def test_same_meal_cannot_be_recorded_twice(db, admin):
    record(admin)
    assert 'already recorded' in record(admin, is_present='0')
    assert db('SELECT Is_Present FROM daily_attendance') == [(1,)]


@pytest.mark.parametrize('changes', [
    {'date': (date.today() + timedelta(days=1)).isoformat()},
    {'date': 'not a date'},
    {'is_present': '7'},
    {'meal_type': 'Supper'},
    {'student_id': ''},
    {'student_id': '999'},
])
def test_wrong_attendance_is_refused(db, admin, changes):
    assert 'flash-error' in record(admin, **changes)
    assert db('SELECT COUNT(*) FROM daily_attendance') == [(0,)]


def test_whole_meal_can_be_saved_and_corrected(db, admin):
    meal = {'date': TODAY, 'meal': 'Dinner', 'student_id': ['1', '2', '3']}
    assert '2 ate, 1 did not' in admin.send('/attendance/meal', **meal, present=['1', '2'])
    assert summary(db, 'Dinner') == [(2,)]

    admin.send('/attendance/meal', **meal, present=['3'])
    assert db('SELECT Student_ID FROM daily_attendance WHERE Is_Present = 1') == [(3,)]
    assert summary(db, 'Dinner') == [(1,)]


# ── Weekly menu ──

def test_menu_item_in_use_cannot_be_deleted(db, admin):
    admin.send('/menu/items/add', name='Rice', unit='g', amount='150')
    (item_id,), = db('SELECT Item_ID FROM menu_items')
    admin.send('/menu/meal', day='Sunday', meal='Lunch', item_id=str(item_id))
    assert 'Take it off the menu first' in admin.send(f'/menu/items/delete/{item_id}')

    admin.send('/menu/meal', day='Sunday', meal='Lunch')
    admin.send(f'/menu/items/delete/{item_id}')
    assert db('SELECT COUNT(*) FROM menu_items') == [(0,)]


@pytest.mark.parametrize('amount', ['0', '-5', 'abc', '5000', 'nan'])
def test_impossible_food_amount_is_refused(db, admin, amount):
    assert 'flash-error' in admin.send('/menu/items/add', name='Rice', unit='g', amount=amount)
    assert db('SELECT COUNT(*) FROM menu_items') == [(0,)]
