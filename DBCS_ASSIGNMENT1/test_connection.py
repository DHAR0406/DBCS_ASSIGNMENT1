from db_connection import get_connection

try:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 AS test")
    row = cursor.fetchone()

    print("Connected to SQL Server successfully!")
    print("Test result:", row.test)

    cursor.close()
    conn.close()

except Exception as e:
    print("Connection failed!")
    print(e)