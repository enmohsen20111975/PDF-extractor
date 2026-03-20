"""Check database contents"""
import sqlite3
import os

# Check videos.db
videos_db = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'videos.db')
print(f"Videos DB path: {videos_db}")
print(f"Videos DB exists: {os.path.exists(videos_db)}")
print(f"Videos DB size: {os.path.getsize(videos_db):,} bytes")

conn = sqlite3.connect(videos_db)
c = conn.cursor()

print("\n=== VIDEOS DATABASE ===")
c.execute("SELECT COUNT(*) FROM videos")
print(f"Total videos: {c.fetchone()[0]:,}")

c.execute("SELECT COUNT(*) FROM trainers")
print(f"Total trainers: {c.fetchone()[0]:,}")

print("\n=== VIDEOS BY GRADE ===")
c.execute("SELECT grade, COUNT(*) FROM videos WHERE grade IS NOT NULL GROUP BY grade")
for row in c.fetchall():
    print(f"  {row[0]}: {row[1]:,}")

print("\n=== VIDEOS BY SUBJECT ===")
c.execute("SELECT subject, COUNT(*) FROM videos WHERE subject IS NOT NULL GROUP BY subject ORDER BY COUNT(*) DESC")
for row in c.fetchall():
    print(f"  {row[0]}: {row[1]:,}")

conn.close()
