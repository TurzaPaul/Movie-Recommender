# Create a file called view_db.py
import sqlite3
import pandas as pd

DB_PATH = './data/cineai.db'

conn = sqlite3.connect(DB_PATH)

# View all users
print("\n=== USERS ===")
users = pd.read_sql_query("SELECT id, username, email, created_at FROM users", conn)
print(users)

# View watch history with usernames
print("\n=== WATCH HISTORY ===")
history = pd.read_sql_query("""
    SELECT u.username, wh.movie_title, wh.rating, wh.watched_at 
    FROM watch_history wh 
    JOIN users u ON wh.user_id = u.id 
    ORDER BY wh.watched_at DESC
""", conn)
print(history)

# View movie requests
print("\n=== MOVIE REQUESTS ===")
requests = pd.read_sql_query("""
    SELECT username, movie_name, message, requested_at 
    FROM movie_requests 
    ORDER BY requested_at DESC
""", conn)
print(requests)

conn.close()