"""
Input checks shared by the web app and the console menu.
"""
from datetime import datetime, timedelta


def parse_attendance_date(text):
    """Return the date as YYYY-MM-DD. Raises ValueError with a clear message."""
    today = datetime.now().date()
    try:
        date = datetime.strptime(text.strip(), '%Y-%m-%d').date()
    except ValueError:
        raise ValueError('Choose a valid date (YYYY-MM-DD).') from None
    if date > today:
        raise ValueError('Attendance cannot be recorded for a future date.')
    if date < today - timedelta(days=365):
        raise ValueError('The date is more than a year ago. Check the year.')
    return date.isoformat()
