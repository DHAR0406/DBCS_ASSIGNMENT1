from db_connection import get_connection

conn = get_connection()
cursor = conn.cursor()

cursor.execute("SELECT USER_NAME() AS db_user, SUSER_SNAME() AS login_name")
row = cursor.fetchone()

print("Database user:", row.db_user)
print("Login name:", row.login_name)

cursor.close()
conn.close()