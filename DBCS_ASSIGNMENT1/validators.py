import re
from datetime import datetime


def is_not_empty(value):
    return value is not None and value.strip() != ""


def is_valid_email(email):
    email = email.strip() if email else ""
    return re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email) is not None


def is_valid_phone(phone):
    phone = phone.strip() if phone else ""
    return re.match(r"^[0-9+\-\s]{8,15}$", phone) is not None


def is_valid_username(username):
    username = username.strip() if username else ""
    return re.match(r"^[A-Za-z0-9_]{3,50}$", username) is not None


def is_valid_password(password):
    return password is not None and 6 <= len(password) <= 100


def is_valid_date(date_text):
    try:
        datetime.strptime(date_text, "%Y-%m-%d")
        return True
    except (ValueError, TypeError):
        return False


def is_valid_ic_number(ic_number):
    """Malaysian IC number: exactly 12 digits, no dashes."""
    ic_number = ic_number.strip() if ic_number else ""
    return re.match(r"^\d{12}$", ic_number) is not None


def is_valid_staff_id(staff_id):
    """Staff ID format: ST followed by 2+ digits, e.g. ST01, ST02."""
    staff_id = staff_id.strip() if staff_id else ""
    return re.match(r"^ST\d{2,}$", staff_id) is not None


def is_valid_parcel_id(parcel_id):
    """Parcel ID format: P followed by 2+ digits, e.g. P01, P02."""
    parcel_id = parcel_id.strip() if parcel_id else ""
    return re.match(r"^P\d{2,}$", parcel_id) is not None


def is_valid_feedback_message(message):
    message = message.strip() if message else ""

    if len(message) < 5:
        return False

    if len(message) > 500:
        return False

    return True