from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from db_connection import get_connection_by_role, set_session_context

from validators import (
    is_valid_phone,
    is_valid_feedback_message
)


user_bp = Blueprint("user_routes", __name__)


def get_user_cursor():
    conn = get_connection_by_role("User")
    cursor = conn.cursor()
    set_session_context(cursor, role="User", username=session["username"])
    return conn, cursor


# -------------------------
# USER / STUDENT DASHBOARD
# -------------------------

@user_bp.route("/student_dashboard")
def student_dashboard():
    if "username" not in session or session.get("role") != "User":
        flash("Please log in to access this page.", "danger")
        return redirect(url_for("auth.user_login"))

    try:
        conn, cursor = get_user_cursor()

        cursor.execute("""
            SELECT id, parcel_id, student_id, username, student_contact, courier_id, collected
            FROM dbo.parcels
            WHERE username = ?
            ORDER BY id DESC
        """, session["username"])

        parcels = cursor.fetchall()

        cursor.execute("""
            SELECT COUNT(*)
            FROM dbo.notifications
            WHERE username = ?
        """, session["username"])

        has_notification = cursor.fetchone()[0] > 0

        cursor.close()
        conn.close()

        return render_template(
            "user_dashboard.html",
            parcels=parcels,
            has_notification=has_notification
        )

    except Exception as e:
        return f"Database error: {e}"


# -------------------------
# USER NOTIFICATIONS
# -------------------------

@user_bp.route("/view_notifications")
def view_notifications():
    if "username" not in session or session.get("role") != "User":
        flash("Please log in to access this page.", "danger")
        return redirect(url_for("auth.user_login"))

    try:
        conn, cursor = get_user_cursor()

        cursor.execute("""
            SELECT id, username, message, created_at
            FROM dbo.notifications
            WHERE username = ?
            ORDER BY id DESC
        """, session["username"])

        notifications = cursor.fetchall()

        cursor.close()
        conn.close()

        return render_template("view_notifications.html", notifications=notifications)

    except Exception as e:
        return f"Database error: {e}"


# -------------------------
# COLLECTION PAGE
# -------------------------

@user_bp.route("/collection")
def collection_page():
    if "username" not in session or session.get("role") != "User":
        flash("Access denied! Students only.", "danger")
        return redirect(url_for("auth.user_login"))

    try:
        conn, cursor = get_user_cursor()

        cursor.execute("""
            SELECT id, parcel_id, student_id, username, student_contact, courier_id, collected
            FROM dbo.parcels
            WHERE username = ?
            ORDER BY id DESC
        """, session["username"])

        parcels = cursor.fetchall()

        cursor.close()
        conn.close()

        return render_template("collection.html", parcels=parcels)

    except Exception as e:
        return f"Database error: {e}"


@user_bp.route("/mark_collected/<int:parcel_id>", methods=["POST"])
def mark_collected(parcel_id):
    if "username" not in session or session.get("role") != "User":
        flash("Access denied! Students only.", "danger")
        return redirect(url_for("auth.user_login"))

    try:
        conn, cursor = get_user_cursor()

        cursor.execute("""
            SELECT username
            FROM dbo.parcels
            WHERE id = ?
        """, parcel_id)

        parcel = cursor.fetchone()

        if not parcel:
            flash("Parcel not found.", "danger")
            cursor.close()
            conn.close()
            return redirect(url_for("user_routes.collection_page"))

        if parcel.username != session["username"]:
            flash("You are not authorized to mark this parcel as collected.", "danger")
            cursor.close()
            conn.close()
            return redirect(url_for("user_routes.collection_page"))

        cursor.execute("""
            UPDATE dbo.parcels
            SET collected = 1
            WHERE id = ?
        """, parcel_id)

        conn.commit()
        cursor.close()
        conn.close()

        flash("Parcel marked as collected!", "success")
        return redirect(url_for("user_routes.collection_page"))

    except Exception as e:
        flash(f"Database error: {e}", "danger")
        return redirect(url_for("user_routes.collection_page"))


# -------------------------
# FEEDBACK
# -------------------------

@user_bp.route("/feedback_form")
def feedback_form():
    if "username" not in session or session.get("role") != "User":
        flash("Please log in as a user to access feedback form.", "danger")
        return redirect(url_for("auth.user_login"))

    return render_template("feedback_form.html")


@user_bp.route("/submit_feedback", methods=["POST"])
def submit_feedback():
    if "username" not in session or session.get("role") != "User":
        flash("Please log in as a user to submit feedback.", "danger")
        return redirect(url_for("auth.user_login"))

    phone_number = request.form.get("phone_number", "").strip()
    message = request.form.get("message", "").strip()

    if not is_valid_phone(phone_number):
        return render_template("feedback_form.html", error="Invalid phone number format.")

    if not is_valid_feedback_message(message):
        return render_template("feedback_form.html", error="Feedback must be between 5 and 500 characters.")

    try:
        conn, cursor = get_user_cursor()

        cursor.execute("""
            INSERT INTO dbo.feedback (username, phone_number, message)
            VALUES (?, ?, ?)
        """, session["username"], phone_number, message)

        conn.commit()
        cursor.close()
        conn.close()

        flash("Feedback submitted successfully!", "success")
        return redirect(url_for("user_routes.student_dashboard"))

    except Exception as e:
        return render_template("feedback_form.html", error=f"Database error: {e}")


# from flask import Blueprint, render_template, request, redirect, url_for, session, flash

# from db_connection import get_connection
# from utils.security import no_cache_render

# from validators import (
#     is_valid_phone,
#     is_valid_feedback_message
# )


# user_bp = Blueprint("user_routes", __name__)


# # -------------------------
# # USER / STUDENT DASHBOARD
# # -------------------------

# @user_bp.route("/student_dashboard")
# def student_dashboard():
#     if "username" not in session or session.get("role") != "User":
#         flash("Please log in to access this page.", "danger")
#         return redirect(url_for("auth.user_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("""
#             SELECT id, parcel_id, student_id, username, student_contact, courier_id, collected
#             FROM dbo.parcels
#             WHERE username = ?
#             ORDER BY id DESC
#         """, session["username"])

#         parcels = cursor.fetchall()

#         cursor.execute("""
#             SELECT COUNT(*)
#             FROM dbo.notifications
#             WHERE username = ?
#         """, session["username"])

#         has_notification = cursor.fetchone()[0] > 0

#         cursor.close()
#         conn.close()

#         return render_template(
#             "user_dashboard.html",
#             parcels=parcels,
#             has_notification=has_notification
#         )

#     except Exception as e:
#         return f"Database error: {e}"


# # -------------------------
# # USER NOTIFICATIONS
# # -------------------------

# @user_bp.route("/view_notifications")
# def view_notifications():
#     if "username" not in session or session.get("role") != "User":
#         flash("Please log in to access this page.", "danger")
#         return redirect(url_for("auth.user_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("""
#             SELECT id, username, message, created_at
#             FROM dbo.notifications
#             WHERE username = ?
#             ORDER BY id DESC
#         """, session["username"])

#         notifications = cursor.fetchall()

#         cursor.close()
#         conn.close()

#         return render_template("view_notifications.html", notifications=notifications)

#     except Exception as e:
#         return f"Database error: {e}"


# # -------------------------
# # COLLECTION PAGE
# # -------------------------

# @user_bp.route("/collection")
# def collection_page():
#     if "username" not in session or session.get("role") != "User":
#         flash("Access denied! Students only.", "danger")
#         return redirect(url_for("auth.user_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("""
#             SELECT id, parcel_id, student_id, username, student_contact, courier_id, collected
#             FROM dbo.parcels
#             WHERE username = ?
#             ORDER BY id DESC
#         """, session["username"])

#         parcels = cursor.fetchall()

#         cursor.close()
#         conn.close()

#         return render_template("collection.html", parcels=parcels)

#     except Exception as e:
#         return f"Database error: {e}"


# @user_bp.route("/mark_collected/<int:parcel_id>", methods=["POST"])
# def mark_collected(parcel_id):
#     if "username" not in session or session.get("role") != "User":
#         flash("Access denied! Students only.", "danger")
#         return redirect(url_for("auth.user_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("""
#             SELECT username
#             FROM dbo.parcels
#             WHERE id = ?
#         """, parcel_id)

#         parcel = cursor.fetchone()

#         if not parcel:
#             flash("Parcel not found.", "danger")
#             cursor.close()
#             conn.close()
#             return redirect(url_for("user_routes.collection_page"))

#         if parcel.username != session["username"]:
#             flash("You are not authorized to mark this parcel as collected.", "danger")
#             cursor.close()
#             conn.close()
#             return redirect(url_for("user_routes.collection_page"))

#         cursor.execute("""
#             UPDATE dbo.parcels
#             SET collected = 1
#             WHERE id = ?
#         """, parcel_id)

#         conn.commit()
#         cursor.close()
#         conn.close()

#         flash("Parcel marked as collected!", "success")
#         return redirect(url_for("user_routes.collection_page"))

#     except Exception as e:
#         flash(f"Database error: {e}", "danger")
#         return redirect(url_for("user_routes.collection_page"))


# # -------------------------
# # FEEDBACK
# # -------------------------

# @user_bp.route("/feedback_form")
# def feedback_form():
#     if "username" not in session or session.get("role") != "User":
#         flash("Please log in as a user to access feedback form.", "danger")
#         return redirect(url_for("auth.user_login"))

#     return render_template("feedback_form.html")


# @user_bp.route("/submit_feedback", methods=["POST"])
# def submit_feedback():
#     if "username" not in session or session.get("role") != "User":
#         flash("Please log in as a user to submit feedback.", "danger")
#         return redirect(url_for("auth.user_login"))

#     phone_number = request.form.get("phone_number", "").strip()
#     message = request.form.get("message", "").strip()

#     if not is_valid_phone(phone_number):
#         return render_template("feedback_form.html", error="Invalid phone number format.")

#     if not is_valid_feedback_message(message):
#         return render_template("feedback_form.html", error="Feedback must be between 5 and 500 characters.")

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("""
#             INSERT INTO dbo.feedback (username, phone_number, message)
#             VALUES (?, ?, ?)
#         """, session["username"], phone_number, message)

#         conn.commit()
#         cursor.close()
#         conn.close()

#         flash("Feedback submitted successfully!", "success")
#         return redirect(url_for("user_routes.student_dashboard"))

#     except Exception as e:
#         return render_template("feedback_form.html", error=f"Database error: {e}")