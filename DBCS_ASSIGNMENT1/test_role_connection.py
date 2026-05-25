from db_connection import get_connection_by_role, set_session_context


# Test user ali
conn = get_connection_by_role("User")
cursor = conn.cursor()

set_session_context(cursor, role="User", username="ali")

cursor.execute("""
    SELECT id, parcel_id, username, courier_id, collected
    FROM dbo.parcels
    ORDER BY id
""")

rows = cursor.fetchall()

print("User ali visible parcels:")
for row in rows:
    print(row)

cursor.close()
conn.close()


# Test courier 1
conn = get_connection_by_role("Courier", courier_id=1)
cursor = conn.cursor()

set_session_context(cursor, role="Courier", courier_id=1)

cursor.execute("""
    SELECT id, parcel_id, username, courier_id, collected
    FROM dbo.parcels
    ORDER BY id
""")

rows = cursor.fetchall()

print("\nCourier 1 visible parcels:")
for row in rows:
    print(row)

cursor.close()
conn.close()