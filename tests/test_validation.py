"""Input checks shared by the web app and the console."""
from datetime import date, timedelta

import pytest

from core.validation import clean_student_field, parse_attendance_date


def test_extra_spaces_are_removed():
    assert clean_student_field('name', '  Rahim   Uddin ') == 'Rahim Uddin'


def test_bangla_names_are_accepted():
    assert clean_student_field('name', 'রহিম উদ্দিন') == 'রহিম উদ্দিন'


@pytest.mark.parametrize('text', ['', '   ', '---', 'x' * 101])
def test_empty_or_too_long_names_are_refused(text):
    with pytest.raises(ValueError):
        clean_student_field('name', text)


def test_attendance_can_be_recorded_for_today_and_last_year():
    today = date.today()
    for day in (today, today - timedelta(days=365)):
        assert parse_attendance_date(day.isoformat()) == day.isoformat()


@pytest.mark.parametrize('days', [1, -366])
def test_future_and_very_old_dates_are_refused(days):
    with pytest.raises(ValueError):
        parse_attendance_date((date.today() + timedelta(days=days)).isoformat())


@pytest.mark.parametrize('text', ['', 'yesterday', '2026-02-30', '31/12/2026'])
def test_text_that_is_not_a_date_is_refused(text):
    with pytest.raises(ValueError):
        parse_attendance_date(text)
