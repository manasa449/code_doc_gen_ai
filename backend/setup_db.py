import sqlite3

# Create database and tables
conn = sqlite3.connect('documentation.db')
cursor = conn.cursor()

# Create Users table
cursor.execute('''
    CREATE TABLE IF NOT EXISTS Users (
        user_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL
    )
''')

# Create Orders table
cursor.execute('''
    CREATE TABLE IF NOT EXISTS Orders (
        order_id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL,
        amount DECIMAL(10, 2),
        FOREIGN KEY (user_id) REFERENCES Users(user_id)
    )
''')

conn.commit()
print("✅ Database created successfully!")
print("📊 Tables created: Users, Orders")
conn.close()
