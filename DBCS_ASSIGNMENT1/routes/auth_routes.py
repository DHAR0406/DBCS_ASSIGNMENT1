from flask import Blueprint, render_template, request, redirect, url_for, session, flash, make_response
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import limiter
from db_connection import get_connection

from validators import (
    is_valid_email,
    is_valid_phone,
    is_valid_username,
    is_valid_password,
    is_valid_date,
    is_not_empty,
    is_valid_ic_number,
    is_valid_staff_id,
    is_valid_parcel_id,
)

from utils.security import (
    validate_login_input,
    check_lockout,
    record_failed_attempt,
    clear_attempts,
)


auth_bp = Blueprint("auth", __name__)


def no_cache_response(template, **kwargs):
    """Render a template and add no-cache headers so back button can't restore dashboard."""
    resp = make_response(render_template(template, **kwargs))
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
    resp.headers["Pragma"] = "no-cache"
    return resp


# -------------------------
# BASIC PAGES
# -------------------------

@auth_bp.route("/")
def home():
    return render_template("home.html")


@auth_bp.route("/dashboard")
def dashboard():
    if "username" in session:
        return render_template("dashboard.html", username=session["username"], role=session["role"])
    return redirect(url_for("auth.home"))


@auth_bp.route("/logout")
def logout():
    session.clear()
    resp = make_response(redirect(url_for("auth.home")))
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
    resp.headers["Pragma"] = "no-cache"
    return resp


# -------------------------
# ADMIN LOGIN
# -------------------------

@auth_bp.route("/admin_login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        locked, seconds = check_lockout()
        if locked:
            return render_template("admin_login.html", lockout=True, seconds=seconds)

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        input_error = validate_login_input(username, password, is_valid_username, is_valid_password)
        if input_error:
            now_locked, secs = record_failed_attempt()
            return render_template("admin_login.html", error=input_error,
                                   lockout=now_locked, seconds=secs)

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, admin_username, admin_password, role
                FROM dbo.admins WHERE admin_username = ?
            """, username)
            admin = cursor.fetchone()
            cursor.close()
            conn.close()

            if admin and check_password_hash(admin.admin_password, password):
                clear_attempts()
                session["username"] = admin.admin_username
                session["role"] = admin.role
                return redirect(url_for("admin.admin_dashboard"))

            now_locked, secs = record_failed_attempt()
            return render_template("admin_login.html", error="Invalid Admin credentials!",
                                   lockout=now_locked, seconds=secs)

        except Exception as e:
            return render_template("admin_login.html", error=f"Database error: {e}")

    return render_template("admin_login.html")


# -------------------------
# USER REGISTER / LOGIN
# -------------------------

@auth_bp.route("/user_register", methods=["GET", "POST"])
@limiter.limit("10 per hour")
def user_register():
    if request.method == "POST":
        full_name    = request.form.get("full_name", "").strip()
        dob          = request.form.get("dob", "").strip()
        phone_number = request.form.get("phone_number", "").strip()
        email        = request.form.get("email", "").strip()
        gender       = request.form.get("gender", "").strip()
        ic_number    = request.form.get("ic_number", "").strip()
        address      = request.form.get("address", "").strip()
        username     = request.form.get("username", "").strip()
        password     = request.form.get("password", "")

        if not is_not_empty(full_name):
            return render_template("user_register.html", error="Full name is required.")
        if not is_valid_date(dob):
            return render_template("user_register.html", error="Invalid date of birth format.")
        if not is_valid_phone(phone_number):
            return render_template("user_register.html", error="Invalid phone number format.")
        if not is_valid_email(email):
            return render_template("user_register.html", error="Invalid email format.")
        if not is_not_empty(gender):
            return render_template("user_register.html", error="Gender is required.")
        if not is_valid_ic_number(ic_number):
            return render_template("user_register.html", error="IC number must be exactly 12 digits (e.g. 990101012345).")
        if not is_not_empty(address):
            return render_template("user_register.html", error="Address is required.")
        if not is_valid_username(username):
            return render_template("user_register.html",
                error="Username must be 3–50 characters and contain only letters, numbers, or underscore.")
        if not is_valid_password(password):
            return render_template("user_register.html", error="Password must be at least 6 characters.")

        hashed_password = generate_password_hash(password, method="pbkdf2:sha256")

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) FROM dbo.users
                WHERE username = ? OR email = ? OR ic_number = ?
            """, username, email, ic_number)
            if cursor.fetchone()[0] > 0:
                cursor.close(); conn.close()
                return render_template("user_register.html",
                    error="User with this username, email, or IC already exists!")

            cursor.execute("""
                INSERT INTO dbo.users
                (full_name, dob, phone_number, email, gender, ic_number, address, username, password, role)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, full_name, dob, phone_number, email, gender, ic_number, address, username, hashed_password, "User")
            conn.commit(); cursor.close(); conn.close()
            return redirect(url_for("auth.user_login"))

        except Exception as e:
            return render_template("user_register.html", error=f"Database error: {e}")

    return render_template("user_register.html")


@auth_bp.route("/user_login", methods=["GET", "POST"])
def user_login():
    if request.method == "POST":
        locked, seconds = check_lockout()
        if locked:
            return render_template("user_login.html", lockout=True, seconds=seconds)

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        input_error = validate_login_input(username, password, is_valid_username, is_valid_password)
        if input_error:
            now_locked, secs = record_failed_attempt()
            return render_template("user_login.html", error=input_error,
                                   lockout=now_locked, seconds=secs)

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, username, password, ic_number, role FROM dbo.users WHERE username = ?
            """, username)
            user_row = cursor.fetchone()
            cursor.close(); conn.close()

            if user_row and check_password_hash(user_row.password, password):
                clear_attempts()
                session["username"] = user_row.username
                session["role"] = user_row.role
                session["student_id"] = user_row.ic_number
                return redirect(url_for("user_routes.student_dashboard"))

            now_locked, secs = record_failed_attempt()
            return render_template("user_login.html", error="Invalid credentials!",
                                   lockout=now_locked, seconds=secs)

        except Exception as e:
            return render_template("user_login.html", error=f"Database error: {e}")

    return render_template("user_login.html")


# -------------------------
# STAFF REGISTER / LOGIN
# -------------------------

@auth_bp.route("/staff_register", methods=["GET", "POST"])
@limiter.limit("10 per hour")
def staff_register():
    if request.method == "POST":
        staff_email   = request.form.get("staff_email", "").strip()
        staff_id      = request.form.get("staff_id", "").strip()
        staff_password= request.form.get("staff_password", "")
        staff_name    = request.form.get("staff_name", "").strip()
        staff_contact = request.form.get("staff_contact", "").strip()

        if not is_valid_email(staff_email):
            return render_template("staff_register.html", error="Invalid staff email format.")
        if not is_valid_staff_id(staff_id):
            return render_template("staff_register.html",
                error="Staff ID must follow the format ST01, ST02, etc.")
        if not is_valid_password(staff_password):
            return render_template("staff_register.html", error="Password must be at least 6 characters.")
        if not is_valid_username(staff_name):
            return render_template("staff_register.html", error="Staff name is invalid.")
        if not is_valid_phone(staff_contact):
            return render_template("staff_register.html", error="Invalid staff contact format.")

        hashed_password = generate_password_hash(staff_password, method="pbkdf2:sha256")

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) FROM dbo.staff
                WHERE staff_id = ? OR staff_email = ? OR staff_contact = ?
            """, staff_id, staff_email, staff_contact)
            if cursor.fetchone()[0] > 0:
                cursor.close(); conn.close()
                return render_template("staff_register.html",
                    error="Staff with this ID, email, or contact already exists!")

            cursor.execute("""
                INSERT INTO dbo.staff (staff_email, staff_id, staff_password, staff_name, staff_contact)
                VALUES (?, ?, ?, ?, ?)
            """, staff_email, staff_id, hashed_password, staff_name, staff_contact)
            conn.commit(); cursor.close(); conn.close()
            return redirect(url_for("auth.staff_login"))

        except Exception as e:
            return render_template("staff_register.html", error=f"Database error: {e}")

    return render_template("staff_register.html")


@auth_bp.route("/staff_login", methods=["GET", "POST"])
def staff_login():
    if request.method == "POST":
        locked, seconds = check_lockout()
        if locked:
            return render_template("staff_login.html", lockout=True, seconds=seconds)

        staff_id       = request.form.get("staff_id", "").strip()
        staff_password = request.form.get("staff_password", "")

        # For staff login, validate staff_id format instead of generic username
        if not is_valid_staff_id(staff_id):
            now_locked, secs = record_failed_attempt()
            return render_template("staff_login.html",
                error="Staff ID must follow the format ST01, ST02, etc.",
                lockout=now_locked, seconds=secs)
        if not is_valid_password(staff_password):
            now_locked, secs = record_failed_attempt()
            return render_template("staff_login.html",
                error="Password must be at least 6 characters.",
                lockout=now_locked, seconds=secs)

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, staff_id, staff_name, staff_password FROM dbo.staff WHERE staff_id = ?
            """, staff_id)
            staff = cursor.fetchone()
            cursor.close(); conn.close()

            if staff and check_password_hash(staff.staff_password, staff_password):
                clear_attempts()
                session["username"] = staff.staff_name
                session["staff_id"] = staff.id
                session["role"] = "Staff"
                return redirect(url_for("staff.staff_dashboard"))

            now_locked, secs = record_failed_attempt()
            return render_template("staff_login.html", error="Invalid staff credentials!",
                                   lockout=now_locked, seconds=secs)

        except Exception as e:
            return render_template("staff_login.html", error=f"Database error: {e}")

    return render_template("staff_login.html")


# -------------------------
# COURIER REGISTER / LOGIN
# -------------------------

@auth_bp.route("/courier_register", methods=["GET", "POST"])
@limiter.limit("10 per hour")
def courier_register():
    if request.method == "POST":
        courier_name     = request.form.get("courier_name", "").strip()
        courier_username = request.form.get("courier_username", "").strip()
        courier_password = request.form.get("courier_password", "")
        courier_contact  = request.form.get("courier_contact", "").strip()
        courier_address  = request.form.get("courier_address", "").strip()

        if not is_not_empty(courier_name):
            return render_template("courier_register.html", error="Courier name is required.")
        if not is_valid_username(courier_username):
            return render_template("courier_register.html", error="Invalid courier username format.")
        if not is_valid_password(courier_password):
            return render_template("courier_register.html", error="Password must be at least 6 characters.")
        if not is_valid_phone(courier_contact):
            return render_template("courier_register.html", error="Invalid courier contact format.")
        if not is_not_empty(courier_address):
            return render_template("courier_register.html", error="Courier address is required.")

        hashed_password = generate_password_hash(courier_password, method="pbkdf2:sha256")

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) FROM dbo.couriers
                WHERE courier_username = ? OR courier_contact = ?
            """, courier_username, courier_contact)
            if cursor.fetchone()[0] > 0:
                cursor.close(); conn.close()
                return render_template("courier_register.html",
                    error="Username or contact already exists.")

            cursor.execute("""
                INSERT INTO dbo.couriers
                (courier_name, courier_username, courier_password, courier_contact, courier_address)
                VALUES (?, ?, ?, ?, ?)
            """, courier_name, courier_username, hashed_password, courier_contact, courier_address)
            conn.commit(); cursor.close(); conn.close()
            flash("Courier registered successfully!", "success")
            return redirect(url_for("auth.courier_login"))

        except Exception as e:
            return render_template("courier_register.html", error=f"Database error: {e}")

    return render_template("courier_register.html")


@auth_bp.route("/courier_login", methods=["GET", "POST"])
def courier_login():
    if request.method == "POST":
        locked, seconds = check_lockout()
        if locked:
            return render_template("courier_login.html", lockout=True, seconds=seconds)

        courier_username = request.form.get("courier_username", "").strip()
        courier_password = request.form.get("courier_password", "")

        input_error = validate_login_input(courier_username, courier_password, is_valid_username, is_valid_password)
        if input_error:
            now_locked, secs = record_failed_attempt()
            return render_template("courier_login.html", error=input_error,
                                   lockout=now_locked, seconds=secs)

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, courier_name, courier_username, courier_password
                FROM dbo.couriers WHERE courier_username = ?
            """, courier_username)
            courier = cursor.fetchone()
            cursor.close(); conn.close()

            if courier and check_password_hash(courier.courier_password, courier_password):
                clear_attempts()
                session["courier_id"] = courier.id
                session["username"] = courier.courier_username
                session["role"] = "Courier"
                flash("Login successful!", "success")
                return redirect(url_for("courier_routes.courier"))

            now_locked, secs = record_failed_attempt()
            return render_template("courier_login.html", error="Invalid username or password.",
                                   lockout=now_locked, seconds=secs)

        except Exception as e:
            return render_template("courier_login.html", error=f"Database error: {e}")

    return render_template("courier_login.html")





# from flask import Blueprint, render_template, request, redirect, url_for, session, flash
# from werkzeug.security import generate_password_hash, check_password_hash

# from extensions import limiter
# from db_connection import get_connection

# from validators import (
#     is_valid_email,
#     is_valid_phone,
#     is_valid_username,
#     is_valid_password,
#     is_valid_date,
#     is_not_empty
# )

# from utils.security import validate_login_input


# auth_bp = Blueprint("auth", __name__)


# # -------------------------
# # BASIC PAGES
# # -------------------------

# @auth_bp.route("/")
# def home():
#     return render_template("home.html")


# @auth_bp.route("/user")
# def user():
#     return render_template("user.html")


# @auth_bp.route("/dashboard")
# def dashboard():
#     if "username" in session:
#         return render_template(
#             "dashboard.html",
#             username=session["username"],
#             role=session["role"]
#         )

#     return redirect(url_for("auth.home"))


# @auth_bp.route("/logout")
# def logout():
#     session.clear()
#     return redirect(url_for("auth.home"))


# # -------------------------
# # ADMIN LOGIN
# # -------------------------

# @auth_bp.route("/admin_login", methods=["GET", "POST"])
# @limiter.limit("5 per minute")
# def admin_login():
#     if request.method == "POST":
#         username = request.form.get("username", "").strip()
#         password = request.form.get("password", "")

#         input_error = validate_login_input(
#             username,
#             password,
#             is_valid_username,
#             is_valid_password
#         )

#         if input_error:
#             return render_template("admin_login.html", error=input_error)

#         try:
#             conn = get_connection()
#             cursor = conn.cursor()

#             cursor.execute("""
#                 SELECT id, admin_username, admin_password, role
#                 FROM dbo.admins
#                 WHERE admin_username = ?
#             """, username)

#             admin = cursor.fetchone()

#             cursor.close()
#             conn.close()

#             if admin and check_password_hash(admin.admin_password, password):
#                 session["username"] = admin.admin_username
#                 session["role"] = admin.role
#                 return redirect(url_for("admin.admin_dashboard"))

#             return render_template("admin_login.html", error="Invalid Admin credentials!")

#         except Exception as e:
#             return render_template("admin_login.html", error=f"Database error: {e}")

#     return render_template("admin_login.html")


# # -------------------------
# # USER REGISTER / LOGIN
# # -------------------------

# @auth_bp.route("/user_register", methods=["GET", "POST"])
# @limiter.limit("10 per hour")
# def user_register():
#     if request.method == "POST":
#         full_name = request.form.get("full_name", "").strip()
#         dob = request.form.get("dob", "").strip()
#         phone_number = request.form.get("phone_number", "").strip()
#         email = request.form.get("email", "").strip()
#         gender = request.form.get("gender", "").strip()
#         ic_number = request.form.get("ic_number", "").strip()
#         address = request.form.get("address", "").strip()
#         username = request.form.get("username", "").strip()
#         password = request.form.get("password", "")

#         if not is_not_empty(full_name):
#             return render_template("user_register.html", error="Full name is required.")

#         if not is_valid_date(dob):
#             return render_template("user_register.html", error="Invalid date of birth format.")

#         if not is_valid_phone(phone_number):
#             return render_template("user_register.html", error="Invalid phone number format.")

#         if not is_valid_email(email):
#             return render_template("user_register.html", error="Invalid email format.")

#         if not is_not_empty(gender):
#             return render_template("user_register.html", error="Gender is required.")

#         if not is_not_empty(ic_number):
#             return render_template("user_register.html", error="IC number is required.")

#         if not is_not_empty(address):
#             return render_template("user_register.html", error="Address is required.")

#         if not is_valid_username(username):
#             return render_template(
#                 "user_register.html",
#                 error="Username must be 3–50 characters and contain only letters, numbers, or underscore."
#             )

#         if not is_valid_password(password):
#             return render_template("user_register.html", error="Password must be at least 6 characters.")

#         hashed_password = generate_password_hash(password, method="pbkdf2:sha256")

#         try:
#             conn = get_connection()
#             cursor = conn.cursor()

#             cursor.execute("""
#                 SELECT COUNT(*)
#                 FROM dbo.users
#                 WHERE username = ? OR email = ? OR ic_number = ?
#             """, username, email, ic_number)

#             existing_count = cursor.fetchone()[0]

#             if existing_count > 0:
#                 cursor.close()
#                 conn.close()
#                 return render_template(
#                     "user_register.html",
#                     error="User with this username, email, or IC already exists!"
#                 )

#             cursor.execute("""
#                 INSERT INTO dbo.users
#                 (full_name, dob, phone_number, email, gender, ic_number, address, username, password, role)
#                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
#             """, full_name, dob, phone_number, email, gender, ic_number, address, username, hashed_password, "User")

#             conn.commit()
#             cursor.close()
#             conn.close()

#             return redirect(url_for("auth.user_login"))

#         except Exception as e:
#             return render_template("user_register.html", error=f"Database error: {e}")

#     return render_template("user_register.html")


# @auth_bp.route("/user_login", methods=["GET", "POST"])
# @limiter.limit("3 per minute")
# def user_login():
#     if request.method == "POST":
#         username = request.form.get("username", "").strip()
#         password = request.form.get("password", "")

#         input_error = validate_login_input(
#             username,
#             password,
#             is_valid_username,
#             is_valid_password
#         )

#         if input_error:
#             return render_template("user_login.html", error=input_error)

#         try:
#             conn = get_connection()
#             cursor = conn.cursor()

#             cursor.execute("""
#                 SELECT id, username, password, ic_number, role
#                 FROM dbo.users
#                 WHERE username = ?
#             """, username)

#             user_row = cursor.fetchone()

#             cursor.close()
#             conn.close()

#             if user_row and check_password_hash(user_row.password, password):
#                 session["username"] = user_row.username
#                 session["role"] = user_row.role
#                 session["student_id"] = user_row.ic_number
#                 return redirect(url_for("user_routes.student_dashboard"))

#             return render_template("user_login.html", error="Invalid credentials!")

#         except Exception as e:
#             return render_template("user_login.html", error=f"Database error: {e}")

#     return render_template("user_login.html")


# # -------------------------
# # STAFF REGISTER / LOGIN
# # -------------------------

# @auth_bp.route("/staff_register", methods=["GET", "POST"])
# @limiter.limit("10 per hour")
# def staff_register():
#     if request.method == "POST":
#         staff_email = request.form.get("staff_email", "").strip()
#         staff_id = request.form.get("staff_id", "").strip()
#         staff_password = request.form.get("staff_password", "")
#         staff_name = request.form.get("staff_name", "").strip()
#         staff_contact = request.form.get("staff_contact", "").strip()

#         if not is_valid_email(staff_email):
#             return render_template("staff_register.html", error="Invalid staff email format.")

#         if not is_valid_username(staff_id):
#             return render_template("staff_register.html", error="Invalid staff ID format.")

#         if not is_valid_password(staff_password):
#             return render_template("staff_register.html", error="Password must be at least 6 characters.")

#         if not is_not_empty(staff_name):
#             return render_template("staff_register.html", error="Staff name is required.")

#         if not is_valid_phone(staff_contact):
#             return render_template("staff_register.html", error="Invalid staff contact format.")

#         hashed_password = generate_password_hash(staff_password, method="pbkdf2:sha256")

#         try:
#             conn = get_connection()
#             cursor = conn.cursor()

#             cursor.execute("""
#                 SELECT COUNT(*)
#                 FROM dbo.staff
#                 WHERE staff_id = ? OR staff_email = ? OR staff_contact = ?
#             """, staff_id, staff_email, staff_contact)

#             existing_count = cursor.fetchone()[0]

#             if existing_count > 0:
#                 cursor.close()
#                 conn.close()
#                 return render_template(
#                     "staff_register.html",
#                     error="Staff with this ID, email, or contact already exists!"
#                 )

#             cursor.execute("""
#                 INSERT INTO dbo.staff
#                 (staff_email, staff_id, staff_password, staff_name, staff_contact)
#                 VALUES (?, ?, ?, ?, ?)
#             """, staff_email, staff_id, hashed_password, staff_name, staff_contact)

#             conn.commit()
#             cursor.close()
#             conn.close()

#             return redirect(url_for("auth.staff_login"))

#         except Exception as e:
#             return render_template("staff_register.html", error=f"Database error: {e}")

#     return render_template("staff_register.html")


# @auth_bp.route("/staff_login", methods=["GET", "POST"])
# @limiter.limit("5 per minute")
# def staff_login():
#     if request.method == "POST":
#         staff_id = request.form.get("staff_id", "").strip()
#         staff_password = request.form.get("staff_password", "")

#         input_error = validate_login_input(
#             staff_id,
#             staff_password,
#             is_valid_username,
#             is_valid_password
#         )

#         if input_error:
#             return render_template("staff_login.html", error=input_error)

#         try:
#             conn = get_connection()
#             cursor = conn.cursor()

#             cursor.execute("""
#                 SELECT id, staff_id, staff_name, staff_password
#                 FROM dbo.staff
#                 WHERE staff_id = ?
#             """, staff_id)

#             staff = cursor.fetchone()

#             cursor.close()
#             conn.close()

#             if staff and check_password_hash(staff.staff_password, staff_password):
#                 session["username"] = staff.staff_name
#                 session["staff_id"] = staff.id
#                 session["role"] = "Staff"
#                 return redirect(url_for("staff.staff_dashboard"))

#             return render_template("staff_login.html", error="Invalid staff credentials!")

#         except Exception as e:
#             return render_template("staff_login.html", error=f"Database error: {e}")

#     return render_template("staff_login.html")


# # -------------------------
# # COURIER REGISTER / LOGIN
# # -------------------------

# @auth_bp.route("/courier_register", methods=["GET", "POST"])
# @limiter.limit("10 per hour")
# def courier_register():
#     if request.method == "POST":
#         courier_name = request.form.get("courier_name", "").strip()
#         courier_username = request.form.get("courier_username", "").strip()
#         courier_password = request.form.get("courier_password", "")
#         courier_contact = request.form.get("courier_contact", "").strip()
#         courier_address = request.form.get("courier_address", "").strip()

#         if not is_not_empty(courier_name):
#             return render_template("courier_register.html", error="Courier name is required.")

#         if not is_valid_username(courier_username):
#             return render_template("courier_register.html", error="Invalid courier username format.")

#         if not is_valid_password(courier_password):
#             return render_template("courier_register.html", error="Password must be at least 6 characters.")

#         if not is_valid_phone(courier_contact):
#             return render_template("courier_register.html", error="Invalid courier contact format.")

#         if not is_not_empty(courier_address):
#             return render_template("courier_register.html", error="Courier address is required.")

#         hashed_password = generate_password_hash(courier_password, method="pbkdf2:sha256")

#         try:
#             conn = get_connection()
#             cursor = conn.cursor()

#             cursor.execute("""
#                 SELECT COUNT(*)
#                 FROM dbo.couriers
#                 WHERE courier_username = ? OR courier_contact = ?
#             """, courier_username, courier_contact)

#             existing_count = cursor.fetchone()[0]

#             if existing_count > 0:
#                 cursor.close()
#                 conn.close()
#                 return render_template(
#                     "courier_register.html",
#                     error="Username or contact already exists."
#                 )

#             cursor.execute("""
#                 INSERT INTO dbo.couriers
#                 (courier_name, courier_username, courier_password, courier_contact, courier_address)
#                 VALUES (?, ?, ?, ?, ?)
#             """, courier_name, courier_username, hashed_password, courier_contact, courier_address)

#             conn.commit()
#             cursor.close()
#             conn.close()

#             flash("Courier registered successfully!", "success")
#             return redirect(url_for("auth.courier_login"))

#         except Exception as e:
#             return render_template("courier_register.html", error=f"Database error: {e}")

#     return render_template("courier_register.html")


# @auth_bp.route("/courier_login", methods=["GET", "POST"])
# @limiter.limit("5 per minute")
# def courier_login():
#     if request.method == "POST":
#         courier_username = request.form.get("courier_username", "").strip()
#         courier_password = request.form.get("courier_password", "")

#         input_error = validate_login_input(
#             courier_username,
#             courier_password,
#             is_valid_username,
#             is_valid_password
#         )

#         if input_error:
#             return render_template("courier_login.html", error=input_error)

#         try:
#             conn = get_connection()
#             cursor = conn.cursor()

#             cursor.execute("""
#                 SELECT id, courier_name, courier_username, courier_password
#                 FROM dbo.couriers
#                 WHERE courier_username = ?
#             """, courier_username)

#             courier = cursor.fetchone()

#             cursor.close()
#             conn.close()

#             if courier and check_password_hash(courier.courier_password, courier_password):
#                 session["courier_id"] = courier.id
#                 session["username"] = courier.courier_username
#                 session["role"] = "Courier"
#                 flash("Login successful!", "success")
#                 return redirect(url_for("courier_routes.courier"))

#             return render_template("courier_login.html", error="Invalid username or password.")

#         except Exception as e:
#             return render_template("courier_login.html", error=f"Database error: {e}")

#     return render_template("courier_login.html")