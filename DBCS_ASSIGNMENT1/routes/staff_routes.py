from flask import Blueprint, render_template, redirect, url_for, session, flash

from db_connection import get_connection_by_role, set_session_context


staff_bp = Blueprint("staff", __name__)


def get_staff_or_admin_cursor():
    if session["role"] == "Admin":
        conn = get_connection_by_role("Admin")
        cursor = conn.cursor()
        set_session_context(cursor, role="Admin")
    else:
        conn = get_connection_by_role("Staff")
        cursor = conn.cursor()
        set_session_context(cursor, role="Staff")

    return conn, cursor


@staff_bp.route("/staff_dashboard")
def staff_dashboard():
    if "role" not in session or session["role"] != "Staff":
        flash("Access denied! Staff only.", "danger")
        return redirect(url_for("auth.staff_login"))

    return render_template("staff_dashboard.html", username=session["username"])


@staff_bp.route("/staff_parcels")
def staff_parcels():
    if "role" not in session or session["role"] not in ["Staff", "Admin"]:
        flash("Access denied! Staff/Admin only.", "danger")
        return redirect(url_for("auth.staff_login"))

    try:
        conn, cursor = get_staff_or_admin_cursor()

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

        return render_template(
            "view_parcels.html",
            parcels=parcels,
            role=session["role"]
        )

    except Exception as e:
        return f"Database error: {e}"


@staff_bp.route("/send_notification/<int:parcel_id>", methods=["POST"])
def send_notification(parcel_id):
    if "role" not in session or session["role"] not in ["Staff", "Admin"]:
        flash("Access denied! Staff/Admin only.", "danger")
        return redirect(url_for("auth.staff_login"))

    try:
        conn, cursor = get_staff_or_admin_cursor()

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
            return redirect(url_for("staff.staff_parcels"))

        cursor.execute("""
            INSERT INTO dbo.notifications (username, message)
            VALUES (?, ?)
        """, parcel.username, "Your parcel is ready for pickup!")

        conn.commit()
        cursor.close()
        conn.close()

        flash(f"Notification sent to {parcel.username}!", "success")
        return redirect(url_for("staff.staff_parcels"))

    except Exception as e:
        flash(f"Database error: {e}", "danger")
        return redirect(url_for("staff.staff_parcels"))

# from flask import Blueprint, render_template, redirect, url_for, session, flash

# from db_connection import get_connection
# from utils.security import no_cache_render


# staff_bp = Blueprint("staff", __name__)


# @staff_bp.route("/staff_dashboard")
# def staff_dashboard():
#     if "role" not in session or session["role"] != "Staff":
#         flash("Access denied! Staff only.", "danger")
#         return redirect(url_for("auth.staff_login"))

#     return render_template("staff_dashboard.html", username=session["username"])


# @staff_bp.route("/staff_parcels")
# def staff_parcels():
#     if "role" not in session or session["role"] not in ["Staff", "Admin"]:
#         flash("Access denied! Staff/Admin only.", "danger")
#         return redirect(url_for("auth.staff_login"))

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

#         return render_template(
#             "view_parcels.html",
#             parcels=parcels,
#             role=session["role"]
#         )

#     except Exception as e:
#         return f"Database error: {e}"


# @staff_bp.route("/send_notification/<int:parcel_id>", methods=["POST"])
# def send_notification(parcel_id):
#     if "role" not in session or session["role"] not in ["Staff", "Admin"]:
#         flash("Access denied! Staff/Admin only.", "danger")
#         return redirect(url_for("auth.staff_login"))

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
#             return redirect(url_for("staff.staff_parcels"))

#         cursor.execute("""
#             INSERT INTO dbo.notifications (username, message)
#             VALUES (?, ?)
#         """, parcel.username, "Your parcel is ready for pickup!")

#         conn.commit()
#         cursor.close()
#         conn.close()

#         flash(f"Notification sent to {parcel.username}!", "success")
#         return redirect(url_for("staff.staff_parcels"))

#     except Exception as e:
#         flash(f"Database error: {e}", "danger")
#         return redirect(url_for("staff.staff_parcels"))