from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from db_connection import get_connection_by_role, set_session_context

from validators import (
    is_valid_parcel_id,
    is_valid_username,
    is_valid_phone,
    is_not_empty
)


courier_bp = Blueprint("courier_routes", __name__)


def get_courier_cursor():
    conn = get_connection_by_role("Courier", courier_id=session["courier_id"])
    cursor = conn.cursor()
    set_session_context(cursor, role="Courier", courier_id=session["courier_id"])
    return conn, cursor


@courier_bp.route("/courier")
def courier():
    if "courier_id" not in session or session.get("role") != "Courier":
        flash("Please log in to access this page.", "danger")
        return redirect(url_for("auth.courier_login"))

    try:
        conn, cursor = get_courier_cursor()

        cursor.execute("""
            SELECT id, courier_name, courier_username, courier_contact, courier_address
            FROM dbo.couriers
            WHERE id = ?
        """, session["courier_id"])

        courier_row = cursor.fetchone()

        cursor.execute("""
            SELECT id, parcel_id, student_id, username, student_contact, courier_id, collected
            FROM dbo.parcels
            WHERE courier_id = ?
            ORDER BY id DESC
        """, session["courier_id"])

        parcels = cursor.fetchall()

        cursor.close()
        conn.close()

        return render_template("courier.html", courier=courier_row, parcels=parcels)

    except Exception as e:
        return f"Database error: {e}"


@courier_bp.route("/add_parcel", methods=["GET", "POST"])
def add_parcel():
    if "courier_id" not in session or session.get("role") != "Courier":
        flash("Please log in to access this page.", "danger")
        return redirect(url_for("auth.courier_login"))

    if request.method == "POST":
        parcel_id = request.form.get("parcel_id", "").strip()
        student_id = request.form.get("student_id", "").strip()
        username = request.form.get("username", "").strip()
        student_contact = request.form.get("student_contact", "").strip()

        if not is_valid_parcel_id(parcel_id):
            return render_template("add_parcel.html", error="Invalid parcel ID format.")

        if not is_not_empty(student_id):
            return render_template("add_parcel.html", error="Student ID is required.")

        if not is_valid_username(username):
            return render_template("add_parcel.html", error="Invalid student username format.")

        if not is_valid_phone(student_contact):
            return render_template("add_parcel.html", error="Invalid student contact format.")

        try:
            # -------------------------------------------------
            # Admin connection is used only for global checking.
            # This avoids RLS hiding other couriers' parcel IDs.
            # -------------------------------------------------
            admin_conn = get_connection_by_role("Admin")
            admin_cursor = admin_conn.cursor()
            set_session_context(admin_cursor, role="Admin")

            admin_cursor.execute("""
                SELECT COUNT(*)
                FROM dbo.parcels
                WHERE parcel_id = ?
            """, parcel_id)

            parcel_exists = admin_cursor.fetchone()[0]

            if parcel_exists > 0:
                admin_cursor.close()
                admin_conn.close()
                return render_template("add_parcel.html", error="Parcel ID already exists!")

            admin_cursor.execute("""
                SELECT COUNT(*)
                FROM dbo.users
                WHERE username = ?
            """, username)

            user_exists = admin_cursor.fetchone()[0]

            admin_cursor.close()
            admin_conn.close()

            if user_exists == 0:
                return render_template(
                    "add_parcel.html",
                    error="Student username does not exist. Please register the user first."
                )

            # -------------------------------------------------
            # Courier connection is used for the actual insert.
            # This keeps the insert under courier role permission.
            # -------------------------------------------------
            conn = get_connection_by_role("Courier", courier_id=session["courier_id"])
            cursor = conn.cursor()
            set_session_context(cursor, role="Courier", courier_id=session["courier_id"])

            cursor.execute("""
                INSERT INTO dbo.parcels
                (parcel_id, student_id, username, student_contact, courier_id, collected)
                VALUES (?, ?, ?, ?, ?, ?)
            """, parcel_id, student_id, username, student_contact, session["courier_id"], 0)

            conn.commit()
            cursor.close()
            conn.close()

            flash("Parcel details added successfully!", "success")
            return redirect(url_for("courier_routes.courier"))

        except Exception as e:
            return render_template("add_parcel.html", error=f"Database error: {e}")

    return render_template("add_parcel.html")


@courier_bp.route("/courier_delete_parcel/<int:parcel_id>", methods=["POST"])
def courier_delete_parcel(parcel_id):
    if "courier_id" not in session or session.get("role") != "Courier":
        flash("Please log in to access this page.", "danger")
        return redirect(url_for("auth.courier_login"))

    flash("Courier is not allowed to delete parcels. Please contact admin.", "danger")
    return redirect(url_for("courier_routes.courier"))


# from flask import Blueprint, render_template, request, redirect, url_for, session, flash

# from db_connection import get_connection
# from utils.security import no_cache_render

# from validators import (
#     is_valid_parcel_id,
#     is_valid_username,
#     is_valid_phone,
#     is_not_empty
# )


# courier_bp = Blueprint("courier_routes", __name__)


# @courier_bp.route("/courier")
# def courier():
#     if "courier_id" not in session or session.get("role") != "Courier":
#         flash("Please log in to access this page.", "danger")
#         return redirect(url_for("auth.courier_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("""
#             SELECT id, courier_name, courier_username, courier_contact, courier_address
#             FROM dbo.couriers
#             WHERE id = ?
#         """, session["courier_id"])

#         courier_row = cursor.fetchone()

#         cursor.execute("""
#             SELECT id, parcel_id, student_id, username, student_contact, courier_id, collected
#             FROM dbo.parcels
#             WHERE courier_id = ?
#             ORDER BY id DESC
#         """, session["courier_id"])

#         parcels = cursor.fetchall()

#         cursor.close()
#         conn.close()

#         return render_template("courier.html", courier=courier_row, parcels=parcels)

#     except Exception as e:
#         return f"Database error: {e}"


# @courier_bp.route("/add_parcel", methods=["GET", "POST"])
# def add_parcel():
#     if "courier_id" not in session or session.get("role") != "Courier":
#         flash("Please log in to access this page.", "danger")
#         return redirect(url_for("auth.courier_login"))

#     if request.method == "POST":
#         parcel_id = request.form.get("parcel_id", "").strip()
#         student_id = request.form.get("student_id", "").strip()
#         username = request.form.get("username", "").strip()
#         student_contact = request.form.get("student_contact", "").strip()

#         if not is_valid_parcel_id(parcel_id):
#             return render_template("add_parcel.html", error="Invalid parcel ID format.")

#         if not is_not_empty(student_id):
#             return render_template("add_parcel.html", error="Student ID is required.")

#         if not is_valid_username(username):
#             return render_template("add_parcel.html", error="Invalid student username format.")

#         if not is_valid_phone(student_contact):
#             return render_template("add_parcel.html", error="Invalid student contact format.")

#         try:
#             conn = get_connection()
#             cursor = conn.cursor()

#             cursor.execute("""
#                 SELECT COUNT(*)
#                 FROM dbo.parcels
#                 WHERE parcel_id = ?
#             """, parcel_id)

#             parcel_exists = cursor.fetchone()[0]

#             if parcel_exists > 0:
#                 cursor.close()
#                 conn.close()
#                 return render_template("add_parcel.html", error="Parcel ID already exists!")

#             cursor.execute("""
#                 SELECT COUNT(*)
#                 FROM dbo.users
#                 WHERE username = ?
#             """, username)

#             user_exists = cursor.fetchone()[0]

#             if user_exists == 0:
#                 cursor.close()
#                 conn.close()
#                 return render_template("add_parcel.html", error="Student username does not exist. Please register the user first.")

#             cursor.execute("""
#                 INSERT INTO dbo.parcels
#                 (parcel_id, student_id, username, student_contact, courier_id, collected)
#                 VALUES (?, ?, ?, ?, ?, ?)
#             """, parcel_id, student_id, username, student_contact, session["courier_id"], 0)

#             conn.commit()
#             cursor.close()
#             conn.close()

#             flash("Parcel details added successfully!", "success")
#             return redirect(url_for("courier_routes.courier"))

#         except Exception as e:
#             return render_template("add_parcel.html", error=f"Database error: {e}")

#     return render_template("add_parcel.html")


# @courier_bp.route("/courier_delete_parcel/<int:parcel_id>", methods=["POST"])
# def courier_delete_parcel(parcel_id):
#     if "courier_id" not in session or session.get("role") != "Courier":
#         flash("Please log in to access this page.", "danger")
#         return redirect(url_for("auth.courier_login"))

#     try:
#         conn = get_connection()
#         cursor = conn.cursor()

#         cursor.execute("""
#             SELECT courier_id
#             FROM dbo.parcels
#             WHERE id = ?
#         """, parcel_id)

#         parcel = cursor.fetchone()

#         if not parcel:
#             flash("Parcel not found.", "danger")
#             cursor.close()
#             conn.close()
#             return redirect(url_for("courier_routes.courier"))

#         if parcel.courier_id != session["courier_id"]:
#             flash("You are not authorized to delete this parcel.", "danger")
#             cursor.close()
#             conn.close()
#             return redirect(url_for("courier_routes.courier"))

#         cursor.execute("""
#             DELETE FROM dbo.parcels
#             WHERE id = ? AND courier_id = ?
#         """, parcel_id, session["courier_id"])

#         conn.commit()
#         cursor.close()
#         conn.close()

#         flash("Parcel deleted successfully!", "success")
#         return redirect(url_for("courier_routes.courier"))

#     except Exception as e:
#         flash(f"Database error: {e}", "danger")
#         return redirect(url_for("courier_routes.courier"))