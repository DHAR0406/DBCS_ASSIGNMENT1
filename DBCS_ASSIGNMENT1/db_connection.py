import pyodbc


SERVER = "."
DATABASE = "ParcelSecurityDB"
DRIVER = "{ODBC Driver 17 for SQL Server}"


def get_connection():
    """
    Default developer/admin connection.
    Use this only for testing or routes that do not need RLS.
    """
    return pyodbc.connect(
        f"DRIVER={DRIVER};"
        f"SERVER={SERVER};"
        f"DATABASE={DATABASE};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )


def get_connection_by_role(role, courier_id=None):
    """
    Connect to SQL Server using the correct SQL login based on Flask role.
    This is needed so SQL Server RBAC and RLS work properly.
    """

    if role == "Admin":
        sql_username = "parcel_admin_login"
        sql_password = "ParcelAdmin@12345"       # change if your actual password is different

    elif role == "Staff":
        sql_username = "parcel_staff_login"
        sql_password = "Staff@123"       # change if your actual password is different

    elif role == "User":
        sql_username = "parcel_user_login"
        sql_password = "User@123"        # change if your actual password is different

    elif role == "Courier":
        if courier_id == 1:
            sql_username = "parcel_courier1_login"
            sql_password = "Courier1@123"
        elif courier_id == 2:
            sql_username = "parcel_courier2_login"
            sql_password = "Courier2@123"
        else:
            raise ValueError("Invalid courier_id for courier connection")

    else:
        raise ValueError("Invalid role")

    return pyodbc.connect(
        f"DRIVER={DRIVER};"
        f"SERVER={SERVER};"
        f"DATABASE={DATABASE};"
        f"UID={sql_username};"
        f"PWD={sql_password};"
        "TrustServerCertificate=yes;"
    )


def set_session_context(cursor, role=None, username=None, courier_id=None):
    """
    Sets SQL Server SESSION_CONTEXT for Row-Level Security.
    Must be called after opening a database cursor and before parcel-related queries.
    """

    if role is not None:
        cursor.execute(
            "EXEC sp_set_session_context @key=N'app_role', @value=?",
            role
        )

    if username is not None:
        cursor.execute(
            "EXEC sp_set_session_context @key=N'app_username', @value=?",
            username
        )

    if courier_id is not None:
        cursor.execute(
            "EXEC sp_set_session_context @key=N'courier_id', @value=?",
            courier_id
        )