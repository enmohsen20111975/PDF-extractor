"""Check books.db structure and contents"""
import sqlite3
import os

db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'books.db')
print(f"Database path: {db_path}")
print(f"Database exists: {os.path.exists(db_path)}")
print(f"Database size: {os.path.getsize(db_path):,} bytes")

conn = sqlite3.connect(db_path)
c = conn.cursor()

# Get all tables
print("\n=== TABLES IN DATABASE ===")
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [t[0] for t in c.fetchall()]
print(f"Tables: {tables}")

# Check each table
for table in tables:
    print(f"\n=== {table.upper()} TABLE ===")
    
    # Get table schema
    c.execute(f"PRAGMA table_info({table})")
    columns = c.fetchall()
    print(f"Columns: {[col[1] for col in columns]}")
    
    # Get row count
    c.execute(f"SELECT COUNT(*) FROM {table}")
    count = c.fetchone()[0]
    print(f"Total rows: {count:,}")
    
    # Show sample data
    if count > 0:
        c.execute(f"SELECT * FROM {table} LIMIT 3")
        print(f"Sample rows:")
        for row in c.fetchall():
            print(f"  {row}")

conn.close()
