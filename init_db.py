import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'database.db')

def init_db():
    print(f"Initializing database at {DB_PATH}")
    
    # Connect to the database (creates it if it doesn't exist)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create Users table
    # role can be: 'user', 'admin', 'superadmin'
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'user',
        date_registered TEXT NOT NULL
    )
    ''')
    
    # Create Issues table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS issues (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT NOT NULL,
        user_email TEXT NOT NULL,
        location TEXT NOT NULL,
        issue_desc TEXT NOT NULL,
        dept TEXT NOT NULL,
        status TEXT DEFAULT 'pending',
        image_base64 TEXT,
        date_reported TEXT NOT NULL,
        FOREIGN KEY (user_email) REFERENCES users (email)
    )
    ''')
    
    # Insert Super Admin if not exists
    cursor.execute("SELECT * FROM users WHERE email = 'admin@gov.in'")
    if not cursor.fetchone():
        cursor.execute('''
            INSERT INTO users (name, email, password, role, date_registered)
            VALUES (?, ?, ?, ?, date('now'))
        ''', ('Head Admin', 'admin@gov.in', 'Admin123', 'superadmin'))
        
    # Insert Default Authority Admins if they don't exist
    departments = [
        ('Water Dept', 'water@gov.in', 'Water123', 'admin'),
        ('Road Dept', 'road@gov.in', 'Road123', 'admin'),
        ('Electricity Dept', 'electricity@gov.in', 'Elect123', 'admin'),
        ('Health Dept', 'health@gov.in', 'Health123', 'admin'),
        ('Transport Dept', 'transport@gov.in', 'Trans123', 'admin'),
        ('Parks Dept', 'parks@gov.in', 'Parks123', 'admin'),
        ('Drainage Dept', 'drainage@gov.in', 'Drain123', 'admin')
    ]
    
    for dept_name, email, pwd, role in departments:
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        if not cursor.fetchone():
            cursor.execute('''
                INSERT INTO users (name, email, password, role, date_registered)
                VALUES (?, ?, ?, ?, date('now'))
            ''', (dept_name, email, pwd, role))

    conn.commit()
    conn.close()
    print("Database initialization complete.")

if __name__ == '__main__':
    init_db()
