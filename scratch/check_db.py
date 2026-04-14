import sqlite3
import os

db_path = 'backend/sourcing.db'
if not os.path.exists(db_path):
    print(f"File {db_path} does not exist")
else:
    conn = sqlite3.connect(db_path)
    curr = conn.cursor()
    try:
        curr.execute('SELECT name FROM sqlite_master WHERE type="table"')
        tables = curr.fetchall()
        print("Tables in DB:", tables)
        
        if ('users',) in tables:
            curr.execute('SELECT id, email, created_at FROM users')
            users = curr.fetchall()
            print("Registered Users:", users)
        else:
            print("Table 'users' is MISSING")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        conn.close()
