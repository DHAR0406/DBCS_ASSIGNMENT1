from flask import Blueprint, render_template, redirect, url_for, session, flash

from db_connection import get_connection_by_role, set_session_context


admin_bp = Blueprint("admin", __name__)


def get_admin_cursor():
    conn = get_connection_by_role("Admin")
    cursor = conn.cursor()
    set_session_context(cursor, role="Admin")
    return conn, cursor


def get_feedback_cursor_by_role():
    role = session["role"]

    if role == "Admin":
        conn = get_connection_by_role("Admin")
        cursor = conn.cursor()
        set_session_context(cursor, role="Admin")

    elif role == "Staff":
        conn = get_connection_by_role("Staff")
        cursor = conn.cursor()
        set_session_context(cursor, role="Staff")

    elif role == "Courier":
        conn = get_connection_by_role("Courier", courier_id=session["courier_id"])
        cursor = conn.cursor()
        set_session_context(cursor, role="Courier", courier_id=session["courier_id"])

    else:
        raise ValueError("Invalid role for feedback view")

    return conn, cursor


# -------------------------
# ADMIN DASHBOARD
# -------------------------

@admin_bp.route("/admin_dashboard")
def admin_dashboard():
    if "role" not in session or session["role"] != "Admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("auth.admin_login"))

    return render_template("admin_dashboard.html", username=session["username"])


# -------------------------
# ADMIN VIEW PAGES
# -------------------------

@admin_bp.route("/admin_parcels")
def admin_parcels():
    if "role" not in session or session["role"] != "Admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("auth.admin_login"))

    try:
        conn, cursor = get_admin_cursor()

        cursor.execute("""
            SELECT 
                p.id,
                p.parcel_id,
                p.student_id,
                p.username,
                p.student_contact,
                p.courier_id,
                p.collected,
                c.courier_name
            FROM dbo.parcels p
            LEFT JOIN dbo.couriers c ON p.courier_id = c.id
            ORDER BY p.id DESC
        """)

        parcels = cursor.fetchall()

        cursor.close()
        conn.close()

        return render_template("admin_parcels.html", parcels=parcels, role="Admin")

    except Exception as e:
        return f"Database error: {e}"


@admin_bp.route("/admin_users")
def admin_users():
    if "role" not in session or session["role"] != "Admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("auth.admin_login"))

    try:
        conn, cursor = get_admin_cursor()

        cursor.execute("""
            SELECT id, full_name, dob, phone_number, email, gender,
                   ic_number, address, username, role, created_at
            FROM dbo.users
            ORDER BY id DESC
        """)

        users = cursor.fetchall()

        cursor.close()
        conn.close()

        return render_template("admin_users.html", users=users)

    except Exception as e:
        return f"Database error: {e}"


@admin_bp.route("/admin_staff")
def admin_staff():
    if "role" not in session or session["role"] != "Admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("auth.admin_login"))

    try:
        conn, cursor = get_admin_cursor()

        cursor.execute("""
            SELECT id, staff_email, staff_id, staff_name, staff_contact
            FROM dbo.staff
            ORDER BY id DESC
        """)

        staff_members = cursor.fetchall()

        cursor.close()
        conn.close()

        return render_template("admin_staff.html", staff_members=staff_members)

    except Exception as e:
        return f"Database error: {e}"


@admin_bp.route("/admin_couriers")
def admin_couriers():
    if "role" not in session or session["role"] != "Admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("auth.admin_login"))

    try:
        conn, cursor = get_admin_cursor()

        cursor.execute("""
            SELECT id, courier_name, courier_username, courier_contact, courier_address
            FROM dbo.couriers
            ORDER BY id DESC
        """)

        couriers = cursor.fetchall()

        cursor.close()
        conn.close()

        return render_template("admin_couriers.html", couriers=couriers)

    except Exception as e:
        return f"Database error: {e}"


@admin_bp.route("/admin_notifications")
def admin_notifications():
    if "role" not in session or session["role"] != "Admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("auth.admin_login"))

    try:
        conn, cursor = get_admin_cursor()

        cursor.execute("""
            SELECT id, username, message, created_at
            FROM dbo.notifications
            ORDER BY id DESC
        """)

        notifications = cursor.fetchall()

        cursor.close()
        conn.close()

        return render_template("admin_notifications.html", notifications=notifications)

    except Exception as e:
        return f"Database error: {e}"


# -------------------------
# ADMIN DELETE ACTIONS
# -------------------------

@admin_bp.route("/delete_parcel/<int:parcel_id>", methods=["POST"])
def delete_parcel(parcel_id):
    if "role" not in session or session["role"] != "Admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("auth.admin_login"))

    try:
        conn, cursor = get_admin_cursor()

        cursor.execute("DELETE FROM dbo.parcels WHERE id = ?", parcel_id)

        conn.commit()
        cursor.close()
        conn.close()

        flash("Parcel deleted successfully!", "success")
        return redirect(url_for("admin.admin_parcels"))

    except Exception as e:
        flash(f"Database error: {e}", "danger")
        return redirect(url_for("admin.admin_parcels"))


@admin_bp.route("/delete_user/<int:user_id>", methods=["POST"])
def delete_user(user_id):
    if "role" not in session or session["role"] != "Admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("auth.admin_login"))

    try:
        conn, cursor = get_admin_cursor()

        cursor.execute("SELECT username FROM dbo.users WHERE id = ?", user_id)
        user_row = cursor.fetchone()

        if not user_row:
            flash("User not found.", "danger")
            cursor.close()
            conn.close()
            return redirect(url_for("admin.admin_users"))

        cursor.execute("SELECT COUNT(*) FROM dbo.parcels WHERE username = ?", user_row.username)
        parcel_count = cursor.fetchone()[0]

        if parcel_count > 0:
            flash("Cannot delete this user because they have parcel records. Delete related parcels first.", "danger")
            cursor.close()
            conn.close()
            return redirect(url_for("admin.admin_users"))

        cursor.execute("DELETE FROM dbo.users WHERE id = ?", user_id)

        conn.commit()
        cursor.close()
        conn.close()

        flash("User deleted successfully!", "success")
        return redirect(url_for("admin.admin_users"))

    except Exception as e:
        flash(f"Database error: {e}", "danger")
        return redirect(url_for("admin.admin_users"))


@admin_bp.route("/delete_staff/<int:staff_id>", methods=["POST"])
def delete_staff(staff_id):
    if "role" not in session or session["role"] != "Admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("auth.admin_login"))

    try:
        conn, cursor = get_admin_cursor()

        cursor.execute("DELETE FROM dbo.staff WHERE id = ?", staff_id)

        conn.commit()
        cursor.close()
        conn.close()

        flash("Staff deleted successfully!", "success")
        return redirect(url_for("admin.admin_staff"))

    except Exception as e:
        flash(f"Database error: {e}", "danger")
        return redirect(url_for("admin.admin_staff"))


@admin_bp.route("/delete_courier/<int:courier_id>", methods=["POST"])
def delete_courier(courier_id):
    if "role" not in session or session["role"] != "Admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("auth.admin_login"))

    try:
        conn, cursor = get_admin_cursor()

        cursor.execute("SELECT COUNT(*) FROM dbo.parcels WHERE courier_id = ?", courier_id)
        parcel_count = cursor.fetchone()[0]

        if parcel_count > 0:
            flash("Cannot delete this courier because they have parcel records. Delete related parcels first.", "danger")
            cursor.close()
            conn.close()
            return redirect(url_for("admin.admin_couriers"))

        cursor.execute("DELETE FROM dbo.couriers WHERE id = ?", courier_id)

        conn.commit()
        cursor.close()
        conn.close()

        flash("Courier deleted successfully!", "success")
        return redirect(url_for("admin.admin_couriers"))

    except Exception as e:
        flash(f"Database error: {e}", "danger")
        return redirect(url_for("admin.admin_couriers"))


@admin_bp.route("/delete_notification/<int:notification_id>", methods=["POST"])
def delete_notification(notification_id):
    if "role" not in session or session["role"] != "Admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("auth.admin_login"))

    try:
        conn, cursor = get_admin_cursor()

        cursor.execute("DELETE FROM dbo.notifications WHERE id = ?", notification_id)

        conn.commit()
        cursor.close()
        conn.close()

        flash("Notification deleted successfully!", "success")
        return redirect(url_for("admin.admin_notifications"))

    except Exception as e:
        flash(f"Database error: {e}", "danger")
        return redirect(url_for("admin.admin_notifications"))


# -------------------------
# COLLECTION STATUS
# -------------------------

@admin_bp.route("/view_collection")
def view_collection():
    if "role" not in session or session["role"] != "Admin":
        flash("Access denied! Admins only.", "danger")
        return redirect(url_for("auth.admin_login"))

    try:
        conn, cursor = get_admin_cursor()

        cursor.execute("""
            SELECT 
                username,
                parcel_id,
                CASE 
                    WHEN collected = 1 THEN 'Yes'
                    ELSE 'No'
                END AS collected_status
            FROM dbo.parcels
            ORDER BY id DESC
        """)

        rows = cursor.fetchall()

        collection_data = []
        for row in rows:
            collection_data.append({
                "username": row.username,
                "parcel_id": row.parcel_id,
                "collected": row.collected_status
            })

        cursor.close()
        conn.close()

        return render_template("view_collection.html", collection_data=collection_data)

    except Exception as e:
        return f"Database error: {e}"


# -------------------------
# FEEDBACK VIEW
# Staff, Courier, and Admin can view feedback
# -------------------------

@admin_bp.route("/view_feedback")
def view_feedback():
    if "role" not in session:
        flash("Please log in first.", "danger")
        return redirect(url_for("auth.home"))

    if session["role"] not in ["Admin", "Staff", "Courier"]:
        flash("Access denied.", "danger")
        return redirect(url_for("auth.home"))

    try:
        conn, cursor = get_feedback_cursor_by_role()

        cursor.execute("""
            SELECT id, username, phone_number, message, timestamp
            FROM dbo.feedback
            ORDER BY id DESC
        """)

        feedbacks = cursor.fetchall()

        cursor.close()
        conn.close()

        return render_template("view_feedback.html", feedbacks=feedbacks)

    except Exception as e:
        return f"Database error: {e}"


# 
# from flask import Blueprint, render_template, redirect, url_for, session, flash

# from db_connection import get_connection


# admin_bp = Blueprint("admin", __name__)


# # -------------------------
# # ADMIN DASHBOARD
# # -------------------------

# @admin_bp.route("/admin_dashboard")
# def admin_dashboard():
#     if "role" not in session or session["role"] != "Admin":
#         flash("Access denied! Admins only.", "danger")
#         return redirect(url_for("auth.admin_login"))

#     return render_template("admin_dashboard.html", username=session["username"])


# # -------------------------
# # ADMIN VIEW PAGES
# # -------------------------

# @admin_bp.route("/admin_parcels")
# def admin_parcels():
#     if "role" not in session or session["role"] != "Admin":
#         flash("Access denied! Admins only.", "danger")
#         return redirect(url_for("auth.admin_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("""
#             SELECT 
#                 p.id,
#                 p.parcel_id,
#                 p.student_id,
#                 p.username,
#                 p.student_contact,
#                 p.courier_id,
#                 p.collected,
#                 c.courier_name
#             FROM dbo.parcels p
#             LEFT JOIN dbo.couriers c ON p.courier_id = c.id
#             ORDER BY p.id DESC
#         """)

#         parcels = cursor.fetchall()

#         cursor.close()
#         conn.close()

#         return render_template("admin_parcels.html", parcels=parcels, role="Admin")

#     except Exception as e:
#         return f"Database error: {e}"


# @admin_bp.route("/admin_users")
# def admin_users():
#     if "role" not in session or session["role"] != "Admin":
#         flash("Access denied! Admins only.", "danger")
#         return redirect(url_for("auth.admin_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("""
#             SELECT id, full_name, dob, phone_number, email, gender,
#                    ic_number, address, username, role, created_at
#             FROM dbo.users
#             ORDER BY id DESC
#         """)

#         users = cursor.fetchall()

#         cursor.close()
#         conn.close()

#         return render_template("admin_users.html", users=users)

#     except Exception as e:
#         return f"Database error: {e}"


# @admin_bp.route("/admin_staff")
# def admin_staff():
#     if "role" not in session or session["role"] != "Admin":
#         flash("Access denied! Admins only.", "danger")
#         return redirect(url_for("auth.admin_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("""
#             SELECT id, staff_email, staff_id, staff_name, staff_contact
#             FROM dbo.staff
#             ORDER BY id DESC
#         """)

#         staff_members = cursor.fetchall()

#         cursor.close()
#         conn.close()

#         return render_template("admin_staff.html", staff_members=staff_members)

#     except Exception as e:
#         return f"Database error: {e}"


# @admin_bp.route("/admin_couriers")
# def admin_couriers():
#     if "role" not in session or session["role"] != "Admin":
#         flash("Access denied! Admins only.", "danger")
#         return redirect(url_for("auth.admin_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("""
#             SELECT id, courier_name, courier_username, courier_contact, courier_address
#             FROM dbo.couriers
#             ORDER BY id DESC
#         """)

#         couriers = cursor.fetchall()

#         cursor.close()
#         conn.close()

#         return render_template("admin_couriers.html", couriers=couriers)

#     except Exception as e:
#         return f"Database error: {e}"


# @admin_bp.route("/admin_notifications")
# def admin_notifications():
#     if "role" not in session or session["role"] != "Admin":
#         flash("Access denied! Admins only.", "danger")
#         return redirect(url_for("auth.admin_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("""
#             SELECT id, username, message, created_at
#             FROM dbo.notifications
#             ORDER BY id DESC
#         """)

#         notifications = cursor.fetchall()

#         cursor.close()
#         conn.close()

#         return render_template("admin_notifications.html", notifications=notifications)

#     except Exception as e:
#         return f"Database error: {e}"


# # -------------------------
# # ADMIN DELETE ACTIONS
# # -------------------------

# @admin_bp.route("/delete_parcel/<int:parcel_id>", methods=["POST"])
# def delete_parcel(parcel_id):
#     if "role" not in session or session["role"] != "Admin":
#         flash("Access denied! Admins only.", "danger")
#         return redirect(url_for("auth.admin_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("DELETE FROM dbo.parcels WHERE id = ?", parcel_id)

#         conn.commit()
#         cursor.close()
#         conn.close()

#         flash("Parcel deleted successfully!", "success")
#         return redirect(url_for("admin.admin_parcels"))

#     except Exception as e:
#         flash(f"Database error: {e}", "danger")
#         return redirect(url_for("admin.admin_parcels"))


# @admin_bp.route("/delete_user/<int:user_id>", methods=["POST"])
# def delete_user(user_id):
#     if "role" not in session or session["role"] != "Admin":
#         flash("Access denied! Admins only.", "danger")
#         return redirect(url_for("auth.admin_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("SELECT username FROM dbo.users WHERE id = ?", user_id)
#         user_row = cursor.fetchone()

#         if not user_row:
#             flash("User not found.", "danger")
#             cursor.close()
#             conn.close()
#             return redirect(url_for("admin.admin_users"))

#         cursor.execute("SELECT COUNT(*) FROM dbo.parcels WHERE username = ?", user_row.username)
#         parcel_count = cursor.fetchone()[0]

#         if parcel_count > 0:
#             flash("Cannot delete this user because they have parcel records. Delete related parcels first.", "danger")
#             cursor.close()
#             conn.close()
#             return redirect(url_for("admin.admin_users"))

#         cursor.execute("DELETE FROM dbo.users WHERE id = ?", user_id)

#         conn.commit()
#         cursor.close()
#         conn.close()

#         flash("User deleted successfully!", "success")
#         return redirect(url_for("admin.admin_users"))

#     except Exception as e:
#         flash(f"Database error: {e}", "danger")
#         return redirect(url_for("admin.admin_users"))


# @admin_bp.route("/delete_staff/<int:staff_id>", methods=["POST"])
# def delete_staff(staff_id):
#     if "role" not in session or session["role"] != "Admin":
#         flash("Access denied! Admins only.", "danger")
#         return redirect(url_for("auth.admin_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("DELETE FROM dbo.staff WHERE id = ?", staff_id)

#         conn.commit()
#         cursor.close()
#         conn.close()

#         flash("Staff deleted successfully!", "success")
#         return redirect(url_for("admin.admin_staff"))

#     except Exception as e:
#         flash(f"Database error: {e}", "danger")
#         return redirect(url_for("admin.admin_staff"))


# @admin_bp.route("/delete_courier/<int:courier_id>", methods=["POST"])
# def delete_courier(courier_id):
#     if "role" not in session or session["role"] != "Admin":
#         flash("Access denied! Admins only.", "danger")
#         return redirect(url_for("auth.admin_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("SELECT COUNT(*) FROM dbo.parcels WHERE courier_id = ?", courier_id)
#         parcel_count = cursor.fetchone()[0]

#         if parcel_count > 0:
#             flash("Cannot delete this courier because they have parcel records. Delete related parcels first.", "danger")
#             cursor.close()
#             conn.close()
#             return redirect(url_for("admin.admin_couriers"))

#         cursor.execute("DELETE FROM dbo.couriers WHERE id = ?", courier_id)

#         conn.commit()
#         cursor.close()
#         conn.close()

#         flash("Courier deleted successfully!", "success")
#         return redirect(url_for("admin.admin_couriers"))

#     except Exception as e:
#         flash(f"Database error: {e}", "danger")
#         return redirect(url_for("admin.admin_couriers"))


# @admin_bp.route("/delete_notification/<int:notification_id>", methods=["POST"])
# def delete_notification(notification_id):
#     if "role" not in session or session["role"] != "Admin":
#         flash("Access denied! Admins only.", "danger")
#         return redirect(url_for("auth.admin_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("DELETE FROM dbo.notifications WHERE id = ?", notification_id)

#         conn.commit()
#         cursor.close()
#         conn.close()

#         flash("Notification deleted successfully!", "success")
#         return redirect(url_for("admin.admin_notifications"))

#     except Exception as e:
#         flash(f"Database error: {e}", "danger")
#         return redirect(url_for("admin.admin_notifications"))


# # -------------------------
# # COLLECTION STATUS
# # -------------------------

# @admin_bp.route("/view_collection")
# def view_collection():
#     if "role" not in session or session["role"] != "Admin":
#         flash("Access denied! Admins only.", "danger")
#         return redirect(url_for("auth.admin_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("""
#             SELECT username, collected
#             FROM dbo.parcels
#             ORDER BY id DESC
#         """)

#         rows = cursor.fetchall()

#         collection_data = []
#         for row in rows:
#             collection_data.append({
#                 "username": row.username,
#                 "collected": "Yes" if row.collected else "No"
#             })

#         cursor.close()
#         conn.close()

#         return render_template("view_collection.html", collection_data=collection_data)

#     except Exception as e:
#         return f"Database error: {e}"


# # -------------------------
# # FEEDBACK VIEW
# # Staff, Courier, and Admin can view feedback
# # -------------------------

# @admin_bp.route("/view_feedback")
# def view_feedback():
#     if "role" not in session:
#         flash("Please log in first.", "danger")
#         return redirect(url_for("auth.home"))

#     if session["role"] not in ["Admin", "Staff", "Courier"]:
#         flash("Access denied.", "danger")
#         return redirect(url_for("auth.home"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("""
#             SELECT id, username, phone_number, message, timestamp
#             FROM dbo.feedback
#             ORDER BY id DESC
#         """)

#         feedbacks = cursor.fetchall()

#         cursor.close()
#         conn.close()

#         return render_template("view_feedback.html", feedbacks=feedbacks)

#     except Exception as e:
#         return f"Database error: {e}"