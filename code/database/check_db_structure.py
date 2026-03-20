#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Quick database structure checker."""

import sqlite3
import os
import sys

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

databases = ['books.db', 'quizzes.db', 'videos.db']

for db_name in databases:
    if os.path.exists(db_name):
        print(f"\n{'='*50}")
        print(f"Database: {db_name}")
        print('='*50)
        
        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()
        
        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        
        for (table_name,) in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            print(f"  {table_name}: {count} rows")
        
        conn.close()
    else:
        print(f"\n[NOT FOUND] {db_name}")

print("\n" + "="*50)
print("Done!")
