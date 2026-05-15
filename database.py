# database.py - COMPLETE WITH ALL FIXES AND NEW FUNCTIONS
import sqlite3
import bcrypt
from datetime import datetime
from typing import Optional, List, Dict, Any
import pandas as pd

DB_PATH = './data/cineai.db'

def init_db():
    """Initialize database with all required tables"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Create users table with bio and avatar_url
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                bio TEXT,
                avatar_url TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create watch_history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS watch_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                movie_id INTEGER NOT NULL,
                movie_title TEXT NOT NULL,
                rating INTEGER,
                watched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, movie_id)
            )
        ''')
        
        # Create user_preferences table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                preferred_genres TEXT,
                preferred_era TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id)
            )
        ''')
        
        conn.commit()
        conn.close()
        
        # Initialize requests table
        init_requests_table()
        
        return True
    except Exception as e:
        print(f"Database init error: {e}")
        return False

def init_requests_table():
    """Create movie requests table if not exists"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS movie_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                movie_name TEXT NOT NULL,
                message TEXT,
                requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Init requests table error: {e}")

def submit_movie_request(user_id: int, username: str, movie_name: str, message: str = "") -> bool:
    """Submit a movie request"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO movie_requests (user_id, username, movie_name, message) VALUES (?,?,?,?)",
            (user_id, username, movie_name, message)
        )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Request error: {e}")
        return False

def migrate_database():
    """Add missing columns to existing database"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Check if bio column exists
        cursor.execute("PRAGMA table_info(users)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'bio' not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN bio TEXT")
            print("✓ Added bio column")
        
        if 'avatar_url' not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN avatar_url TEXT")
            print("✓ Added avatar_url column")
        
        conn.commit()
        conn.close()
        
        # Ensure requests table exists
        init_requests_table()
        
        return True
    except Exception as e:
        print(f"Migration error: {e}")
        return False

def register_user(username: str, email: str, password: str) -> Dict[str, Any]:
    """Register a new user"""
    try:
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, password_hash)
        )
        
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        
        return {
            'success': True,
            'user': {
                'id': user_id,
                'username': username,
                'email': email
            }
        }
    except sqlite3.IntegrityError as e:
        if 'username' in str(e):
            return {'success': False, 'error': 'Username already exists'}
        elif 'email' in str(e):
            return {'success': False, 'error': 'Email already exists'}
        return {'success': False, 'error': str(e)}
    except Exception as e:
        return {'success': False, 'error': str(e)}

def login_user(username: str, password: str) -> Optional[Dict[str, Any]]:
    """Login user and return user dict if successful"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT id, username, email, password_hash FROM users WHERE username = ?",
            (username,)
        )
        
        user = cursor.fetchone()
        conn.close()
        
        if user and bcrypt.checkpw(password.encode('utf-8'), user[3]):
            return {
                'id': user[0],
                'username': user[1],
                'email': user[2]
            }
        return None
    except Exception as e:
        print(f"Login error: {e}")
        return None

def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    """Get user by ID"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT id, username, email, bio, avatar_url, created_at FROM users WHERE id = ?",
            (user_id,)
        )
        
        user = cursor.fetchone()
        conn.close()
        
        if user:
            return {
                'id': user[0],
                'username': user[1] if user[1] else 'User',
                'email': user[2] if user[2] else 'No email',
                'bio': user[3] if user[3] else '',
                'avatar_url': user[4] if user[4] else '',
                'created_at': user[5] if user[5] else datetime.now()
            }
        return None
    except Exception as e:
        print(f"Get user error: {e}")
        return None

def update_profile(user_id: int, bio: str = None, avatar_url: str = None) -> bool:
    """Update user profile"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        if bio is not None and avatar_url is not None:
            cursor.execute(
                "UPDATE users SET bio = ?, avatar_url = ? WHERE id = ?",
                (bio, avatar_url, user_id)
            )
        elif bio is not None:
            cursor.execute(
                "UPDATE users SET bio = ? WHERE id = ?",
                (bio, user_id)
            )
        elif avatar_url is not None:
            cursor.execute(
                "UPDATE users SET avatar_url = ? WHERE id = ?",
                (avatar_url, user_id)
            )
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Update profile error: {e}")
        return False

def get_user_profile(user_id: int) -> Dict[str, Any]:
    """Get complete user profile with stats"""
    try:
        user = get_user_by_id(user_id)
        if not user or user is None:
            return {
                'username': 'Unknown',
                'email': 'No email',
                'bio': '',
                'avatar_url': '',
                'created_at': datetime.now(),
                'total_watched': 0,
                'avg_rating': 0,
                'favorite_genre': 'None'
            }
        
        stats = get_user_stats(user_id)
        
        return {
            'id': user.get('id', user_id),
            'username': user.get('username', 'User'),
            'email': user.get('email', 'No email'),
            'bio': user.get('bio', ''),
            'avatar_url': user.get('avatar_url', ''),
            'created_at': user.get('created_at', datetime.now()),
            'total_watched': stats.get('total_watched', 0),
            'avg_rating': stats.get('avg_rating', 0),
            'favorite_genre': stats.get('favorite_genre', 'None')
        }
    except Exception as e:
        print(f"Get user profile error: {e}")
        return {
            'username': 'User',
            'email': 'No email',
            'bio': '',
            'avatar_url': '',
            'created_at': datetime.now(),
            'total_watched': 0,
            'avg_rating': 0,
            'favorite_genre': 'None'
        }

def add_to_history(user_id: int, movie_id: int, movie_title: str, rating: int = None) -> bool:
    """Add a movie to user's watch history"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO watch_history (user_id, movie_id, movie_title, rating, watched_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, movie_id, movie_title, rating, datetime.now()))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Add to history error: {e}")
        return False

def get_user_history(user_id: int, limit: int = None, rating_filter: int = None) -> List[Dict[str, Any]]:
    """Get user's watch history with optional rating filter"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        query = '''
            SELECT movie_id, movie_title, rating, watched_at
            FROM watch_history
            WHERE user_id = ?
        '''
        params = [user_id]
        
        if rating_filter:
            query += " AND rating = ?"
            params.append(rating_filter)
        
        query += " ORDER BY watched_at DESC"
        
        if limit:
            query += f" LIMIT {limit}"
        
        cursor.execute(query, params)
        history = cursor.fetchall()
        conn.close()
        
        return [
            {
                'movie_id': h[0],
                'movie_title': h[1],
                'rating': h[2],
                'watched_at': h[3]
            }
            for h in history
        ]
    except Exception as e:
        print(f"Get history error: {e}")
        return []

def delete_from_history(user_id: int, movie_id: int) -> bool:
    """Delete a movie from user's watch history"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute(
            "DELETE FROM watch_history WHERE user_id = ? AND movie_id = ?",
            (user_id, movie_id)
        )
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Delete from history error: {e}")
        return False

def get_user_ratings(user_id: int) -> List[Dict[str, Any]]:
    """Get all movies user rated with their ratings"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT movie_id, movie_title, rating, watched_at
            FROM watch_history
            WHERE user_id = ? AND rating IS NOT NULL
            ORDER BY watched_at DESC
        ''', (user_id,))
        
        ratings = cursor.fetchall()
        conn.close()
        
        return [
            {
                'movie_id': r[0],
                'movie_title': r[1],
                'rating': r[2],
                'rated_at': r[3]
            }
            for r in ratings
        ]
    except Exception as e:
        print(f"Get user ratings error: {e}")
        return []

def get_user_stats(user_id: int) -> Dict[str, Any]:
    """Get user statistics"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Get total watched
        cursor.execute(
            "SELECT COUNT(*) FROM watch_history WHERE user_id = ?",
            (user_id,)
        )
        total_watched = cursor.fetchone()[0]
        
        # Get average rating
        cursor.execute(
            "SELECT AVG(rating) FROM watch_history WHERE user_id = ? AND rating IS NOT NULL",
            (user_id,)
        )
        avg_rating = cursor.fetchone()[0] or 0
        
        # Favorite genre requires movies_df - handled in app.py
        favorite_genre = "Check in app"
        
        conn.close()
        
        return {
            'total_watched': total_watched,
            'avg_rating': round(avg_rating, 1),
            'favorite_genre': favorite_genre
        }
    except Exception as e:
        print(f"Get user stats error: {e}")
        return {'total_watched': 0, 'avg_rating': 0, 'favorite_genre': 'Unknown'}

def get_favorite_genre(user_id: int, movies_df) -> str:
    """Find most watched genre from user history"""
    try:
        history = get_user_history(user_id)
        if not history:
            return "Not enough data"
        watched_ids = [h['movie_id'] for h in history]
        genre_count = {}
        for movie_id in watched_ids:
            row = movies_df[movies_df['movie_id'] == movie_id]
            if not row.empty:
                genres = row.iloc[0].get('genres', [])
                if isinstance(genres, list):
                    for g in genres:
                        genre_count[g] = genre_count.get(g, 0) + 1
        if not genre_count:
            return "Not enough data"
        return max(genre_count, key=genre_count.get)
    except:
        return "Not enough data"

def update_rating(user_id: int, movie_id: int, rating: int) -> bool:
    """Update rating for a watched movie"""
    try:
        if rating < 1 or rating > 5:
            return False
            
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE watch_history
            SET rating = ?
            WHERE user_id = ? AND movie_id = ?
        ''', (rating, user_id, movie_id))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Update rating error: {e}")
        return False

def get_preferences(user_id: int) -> Optional[Dict[str, Any]]:
    """Get user preferences"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT preferred_genres, preferred_era FROM user_preferences WHERE user_id = ?",
            (user_id,)
        )
        
        prefs = cursor.fetchone()
        conn.close()
        
        if prefs:
            return {
                'preferred_genres': prefs[0].split(',') if prefs[0] else [],
                'preferred_era': prefs[1]
            }
        return {'preferred_genres': [], 'preferred_era': 'All'}
    except Exception as e:
        print(f"Get preferences error: {e}")
        return {'preferred_genres': [], 'preferred_era': 'All'}

def update_preferences(user_id: int, preferred_genres: List[str] = None, preferred_era: str = None) -> bool:
    """Update user preferences"""
    try:
        genres_str = ','.join(preferred_genres) if preferred_genres else None
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO user_preferences (user_id, preferred_genres, preferred_era, updated_at)
            VALUES (?, ?, ?, ?)
        ''', (user_id, genres_str, preferred_era, datetime.now()))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Update preferences error: {e}")
        return False

def get_all_user_histories() -> Dict[int, List[Dict[str, Any]]]:
    """Get all users' histories for collaborative filtering"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT user_id, movie_id, movie_title, rating
            FROM watch_history
            ORDER BY user_id, watched_at DESC
        ''')
        
        histories = cursor.fetchall()
        conn.close()
        
        user_histories = {}
        for h in histories:
            user_id = h[0]
            if user_id not in user_histories:
                user_histories[user_id] = []
            user_histories[user_id].append({
                'movie_id': h[1],
                'movie_title': h[2],
                'rating': h[3]
            })
        
        return user_histories
    except Exception as e:
        print(f"Get all histories error: {e}")
        return {}