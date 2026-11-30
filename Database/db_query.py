from Database.db import get_connection

conn = get_connection()

try:
    with conn.cursor() as cur:
        cur.execute("""
        SELECT current_database(), current_user, version()
    """)

        result = cur.fetchone()

        print("Connected successfully")
        print("Database: ", result[0])
        print("User: ", result[1])

finally:
    conn.close()
