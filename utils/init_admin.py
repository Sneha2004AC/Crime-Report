import sqlite3
from werkzeug.security import generate_password_hash

# Connect to database
conn = sqlite3.connect('database.db')
cur = conn.cursor()

# Admin details
name = 'Admin'
email = 'admin@example.com'
password = generate_password_hash('adminpass')

try:
    cur.execute(
        "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
        (name, email, password, 'admin')
    )
    conn.commit()
    print('✅ Admin created: admin@example.com / adminpass')
except Exception as e:
    print('❌ Could not create admin:', e)
finally:
    conn.close()
