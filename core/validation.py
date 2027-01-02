"""
Input checks shared by the web app and the console menu.
"""
from datetime import datetime, timedelta


# Longest text each column of the students table can hold
STUDENT_LIMITS = {'name': 100, 'room number': 20, 'department': 50}


def clean_student_field(field, text):
    """Return the text without extra spaces. Raises ValueError if it is empty or too long."""
    text = ' '.join(text.split())
    limit = STUDENT_LIMITS[field]
    if not any(character.isalnum() for character in text):
        raise ValueError(f'Enter the {field} of the student.')
    if len(text) > limit:
        raise ValueError(f'The {field} can have at most {limit} characters.')
    return text


def parse_date(text):
    """Return a date object. Raises ValueError with a clear message."""
    try:
        return datetime.strptime(text.strip(), '%Y-%m-%d').date()
    except ValueError:
        raise ValueError('Choose a valid date (YYYY-MM-DD).') from None


def parse_attendance_date(text, what='Attendance'):
    """Return the date as YYYY-MM-DD. Raises ValueError with a clear message."""
    today = datetime.now().date()
    date = parse_date(text)
    if date > today:
        raise ValueError(f'{what} cannot be recorded for a future date.')
    if date < today - timedelta(days=365):
        raise ValueError('The date is more than a year ago. Check the year.')
    return date.isoformat()
