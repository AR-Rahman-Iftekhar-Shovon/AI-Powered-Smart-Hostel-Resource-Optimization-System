"""Reports downloaded as CSV files."""
import csv
import io

import pytest

from conftest import TODAY
from test_web import record

REPORTS = ['attendance-summary', 'meals', 'low-attendance', 'above-average']


def download(admin, name):
    response = admin.get(f'/reports/{name}.csv')
    assert response.mimetype == 'text/csv'
    assert f'{name}-{TODAY}.csv' in response.headers['Content-Disposition']
    return list(csv.reader(io.StringIO(response.data.decode('utf-8-sig'))))


@pytest.fixture
def meals(db, admin):
    """Student 1 eats twice, student 2 once, student 3 never."""
    for student, eaten in (('1', '11'), ('2', '10'), ('3', '00')):
        for meal, ate in zip(('Lunch', 'Dinner'), eaten):
            record(admin, student_id=student, meal_type=meal, is_present=ate)


def test_numbers_in_the_files(admin, meals):
    summary = download(admin, 'attendance-summary')
    assert summary[0] == ['Student ID', 'Name', 'Department', 'Total meals', 'Meals eaten', 'Meals missed', 'Rate (%)']
    assert sorted(summary[1:])[1] == ['2', 'Student 2', 'CSE', '2', '1', '1', '50.0']
    assert download(admin, 'meals')[1:] == [['Lunch', '3', '3', '2', '66.7'], ['Dinner', '3', '3', '1', '33.3']]
    assert download(admin, 'low-attendance')[1:] == [
        ['3', 'Student 3', 'CSE', '2', '0', '0.0'], ['2', 'Student 2', 'CSE', '2', '1', '50.0']]
    assert download(admin, 'above-average')[1:] == [['1', 'Student 1', 'CSE', '2']]


@pytest.mark.parametrize('name', REPORTS)
def test_every_report_has_a_download_link(admin, meals, name):
    assert f'href="/reports/{name}.csv"' in admin.get('/reports').text


@pytest.mark.parametrize('name', REPORTS)
def test_file_without_data_has_only_titles(db, admin, name):
    assert len(download(admin, name)) == 1


def test_bangla_names_stay_and_formulas_are_made_harmless(db, admin):
    db("UPDATE students SET Name = 'রহিম' WHERE Student_ID = 1")
    db("UPDATE students SET Name = '=1+1' WHERE Student_ID = 2")
    record(admin, student_id='1')
    record(admin, student_id='2')
    assert {row[1] for row in download(admin, 'attendance-summary')[1:]} == {'রহিম', "'=1+1"}


def test_student_rows_can_be_searched(admin, meals):
    page = admin.get('/reports').text
    assert 'id="studentSearch"' in page
    assert page.count('data-search="student 3 cse 3"') == 2  # in the summary and low attendance


def test_download_needs_login(visitor):
    assert visitor.get('/reports/meals.csv').headers['Location'] == '/login'


def test_unknown_report_gives_404(admin):
    assert admin.get('/reports/passwords.csv').status_code == 404


def test_download_says_when_the_database_is_down(admin, no_mysql):
    assert 'was not downloaded' in admin.get('/reports/meals.csv', follow_redirects=True).text
