# app.py - COMPLETE MERGED VERSION
import streamlit as st

# MUST BE FIRST
st.set_page_config(
    page_title="CineAI | Intelligent Movie Recommender",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

import pandas as pd
import numpy as np
import pickle
import requests
from difflib import get_close_matches
from datetime import datetime
import base64
import os
from streamlit_cookies_manager import CookieManager
from database import *

# ============ COOKIE MANAGER ============
cookies = CookieManager()
st.markdown("<style>iframe[title='streamlit_cookies_manager'] { display: none; }</style>", unsafe_allow_html=True)

# ============ CONFIGURATION ============
TMDB_API_KEY = "e089ececbb34e2f8f727df3c7aa695e4"
ALL_GENRES = ['Action', 'Adventure', 'Animation', 'Comedy', 'Crime', 'Documentary', 'Drama', 
              'Family', 'Fantasy', 'Horror', 'Mystery', 'Romance', 'Science Fiction', 'Thriller', 'Western']

# ============ SESSION STATE ============
defaults = {
    'user': None, 'logged_in': False,
    'watched_movies': set(), 'watched_loaded': False,
    'current_page': 1, 'show_recommender': False,
    'search_movie': None, 'recommendations': [],
    'active_genres': [], 'top_k': 6,
    'rec_results': [], 'rec_movie': None,
    'sort_by': 'rating'
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ============ CHECK COOKIES FOR EXISTING LOGIN ============
if not st.session_state.logged_in:
    try:
        # Force cookies to be ready
        if not cookies.ready():
            st.stop()
        else:
            user_id = cookies.get('user_id')
            if user_id and user_id != 'None' and user_id != '':
                user = get_user_by_id(int(user_id))
                if user:
                    st.session_state.logged_in = True
                    st.session_state.user = user
                    st.session_state.watched_loaded = False
    except:
        pass

# ============ INIT DATABASE ============
os.makedirs('./data', exist_ok=True)
init_db()

# ============ LOAD ARTIFACTS ============
@st.cache_resource
def load_artifacts():
    """Load movies_complete.pkl and similarity.pkl"""
    paths = [
        './artifacts/movies_complete.pkl',
        '../artifacts/movies_complete.pkl',
        'D:/movie-recommender/artifacts/movies_complete.pkl',
        r'D:\movie-recommender\artifacts\movies_complete.pkl'
    ]
    
    movies_path = None
    for p in paths:
        if os.path.exists(p):
            movies_path = p
            break
    
    if movies_path is None:
        st.error("❌ movies_complete.pkl not found!")
        st.stop()
    
    movies_df = pd.read_pickle(movies_path)
    
    # Fix column names
    if 'genres_list' in movies_df.columns and 'genres' not in movies_df.columns:
        movies_df = movies_df.rename(columns={'genres_list': 'genres'})
    
    # Ensure genres is a list for all rows
    if 'genres' in movies_df.columns:
        movies_df['genres'] = movies_df['genres'].apply(lambda x: x if isinstance(x, list) else [])
    else:
        movies_df['genres'] = [[] for _ in range(len(movies_df))]
    
    # Load similarity
    sim_path = movies_path.replace('movies_complete.pkl', 'similarity.pkl')
    similarity = None
    if os.path.exists(sim_path):
        try:
            with open(sim_path, 'rb') as f:
                similarity = pickle.load(f)
        except:
            pass
    
    return movies_df, similarity

movies_df, similarity_matrix = load_artifacts()

# ============ POSTER FUNCTION ============
@st.cache_data(ttl=86400)
def fetch_poster(movie_id):
    """Fetch poster from TMDB API"""
    try:
        url = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key={TMDB_API_KEY}"
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            poster = response.json().get('poster_path')
            if poster:
                return f"https://image.tmdb.org/t/p/w500{poster}"
    except:
        pass
    
    return f"https://placehold.co/300x450/1a1a2e/ef4444?text=🎬+{movie_id}"

# ============ RECOMMENDATION FUNCTIONS ============
def recommend_by_similarity(movie_title, top_k=10):
    """Find movies similar to given title using similarity matrix"""
    matches = movies_df[movies_df['title'] == movie_title]
    if matches.empty or similarity_matrix is None:
        return []
    
    idx = matches.index[0]
    sim_scores = list(enumerate(similarity_matrix[idx]))
    sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)[1:top_k+1]
    
    results = []
    for i, score in sim_scores:
        row = movies_df.iloc[i]
        release_year = 'Unknown'
        if 'release_date' in row and pd.notna(row['release_date']):
            release_year = str(row['release_date'])[:4]
        
        results.append({
            'movie_id': int(row['movie_id']),
            'title': row['title'],
            'vote_average': float(row.get('vote_average', 0)),
            'release_year': release_year,
            'final_score': float(score),
            'genres': row.get('genres', [])
        })
    return results

def get_movies_by_genre(preferred_genres, top_n=5000):
    """Filter movies that contain ANY of the preferred genres"""
    if not preferred_genres:
        top = movies_df.sort_values('vote_average', ascending=False).head(top_n)
    else:
        def has_genre(genre_list):
            if isinstance(genre_list, list):
                return any(g in genre_list for g in preferred_genres)
            return False
        
        mask = movies_df['genres'].apply(has_genre)
        filtered = movies_df[mask]
        if filtered.empty:
            filtered = movies_df
        top = filtered.sort_values('vote_average', ascending=False).head(top_n)
    
    results = []
    for _, row in top.iterrows():
        release_year = 'Unknown'
        if 'release_date' in row and pd.notna(row['release_date']):
            release_year = str(row['release_date'])[:4]
        
        results.append({
            'movie_id': int(row['movie_id']),
            'title': row['title'],
            'vote_average': float(row.get('vote_average', 0)),
            'release_year': release_year,
            'genres': row.get('genres', []),
            'final_score': float(row.get('vote_average', 0)) / 10
        })
    return results

# ============ LOAD WATCHED MOVIES ============
def load_watched_movies():
    if st.session_state.user and not st.session_state.watched_loaded:
        history = get_user_history(st.session_state.user['id'])
        st.session_state.watched_movies = {h['movie_id'] for h in history}
        st.session_state.watched_loaded = True

# ============ GLOBAL CSS ============
GLOBAL_CSS = """
<style>
    /* Pure black background, red accent */
    .stApp {
        background-color: #000000;
        color: #ffffff;
    }
    section[data-testid="stSidebar"] {
        background-color: #0a0a0a;
        border-right: 1px solid #1a1a1a;
    }
    h1, h2, h3, h4, h5, h6, p, span, label, div {
        color: #ffffff;
    }
    .stButton > button {
        background-color: #ef4444;
        color: #ffffff;
        border: none;
        border-radius: 6px;
        padding: 0.5rem 1rem;
        font-weight: 600;
        transition: background-color 0.2s ease, transform 0.1s ease;
    }
    .stButton > button:hover {
        background-color: #dc2626;
        color: #ffffff;
        transform: translateY(-1px);
    }
    .stTextInput > div > div > input,
    .stTextArea textarea,
    .stSelectbox div[data-baseweb="select"] > div,
    .stMultiSelect div[data-baseweb="select"] > div {
        background-color: #111111 !important;
        color: #ffffff !important;
        border: 1px solid #2a2a2a !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        border-bottom: 1px solid #1a1a1a;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        color: #cfcfcf;
        padding: 10px 18px;
        border-radius: 6px 6px 0 0;
    }
    .stTabs [aria-selected="true"] {
        background-color: #ef4444 !important;
        color: #ffffff !important;
    }

    /* Movie card */
    .movie-card {
        background-color: #0a0a0a;
        border: 1px solid #1a1a1a;
        border-radius: 10px;
        padding: 10px;
        margin-bottom: 14px;
    }
    .movie-card img {
        border-radius: 6px;
        width: 100%;
        display: block;
    }
    .movie-title {
        font-weight: 700;
        font-size: 0.95rem;
        margin: 8px 0 4px 0;
        color: #ffffff;
    }
    .movie-meta {
        font-size: 0.8rem;
        color: #a3a3a3;
        margin-bottom: 6px;
    }
    .genre-pill {
        display: inline-block;
        background-color: rgba(239, 68, 68, 0.15);
        color: #ef4444;
        font-size: 0.7rem;
        padding: 2px 8px;
        border-radius: 999px;
        margin: 2px 4px 2px 0;
    }
    .stat-card {
        background-color: #0a0a0a;
        border: 1px solid #1a1a1a;
        border-radius: 10px;
        padding: 18px;
        text-align: center;
    }
    .stat-number {
        color: #ef4444;
        font-size: 2rem;
        font-weight: 700;
    }
    .stat-label {
        color: #a3a3a3;
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }

    /* Poster hover effects */
    .poster-wrapper {
        position: relative;
        border-radius: 8px;
        overflow: hidden;
        border: 2px solid transparent;
        transition: border-color 0.3s ease, transform 0.3s ease;
    }
    .poster-wrapper:hover {
        border-color: #ef4444;
        transform: scale(1.04);
        box-shadow: 0 0 20px rgba(239,68,68,0.4);
    }
    .movie-poster-img {
        width: 100%;
        aspect-ratio: 2/3;
        object-fit: cover;
        display: block;
    }
    .poster-overlay {
        position: absolute;
        top: 0; left: 0; right: 0; bottom: 0;
        background: rgba(0,0,0,0);
        display: flex;
        align-items: center;
        justify-content: center;
        transition: background 0.3s ease;
    }
    .poster-wrapper:hover .poster-overlay {
        background: rgba(0,0,0,0.5);
    }
    .play-btn {
        color: white;
        font-size: 2.5rem;
        opacity: 0;
        transform: scale(0.8);
        transition: all 0.3s ease;
        text-shadow: 0 0 20px rgba(239,68,68,0.8);
    }
    .poster-wrapper:hover .play-btn {
        opacity: 1;
        transform: scale(1);
    }

    /* Watch button spacer */
    .watch-btn-spacer {
        flex: 1;
    }

    /* Floating animated dots background for login page */
    .dots-bg {
        position: fixed;
        top: 0; left: 0; right: 0; bottom: 0;
        pointer-events: none;
        overflow: hidden;
        z-index: 0;
    }
    .dot {
        position: absolute;
        bottom: -20px;
        background: #ef4444;
        border-radius: 50%;
        opacity: 0.6;
        animation: floatUp linear infinite;
        box-shadow: 0 0 8px rgba(239, 68, 68, 0.7);
    }
    @keyframes floatUp {
        0%   { transform: translateY(0); opacity: 0; }
        10%  { opacity: 0.7; }
        90%  { opacity: 0.4; }
        100% { transform: translateY(-110vh); opacity: 0; }
    }
</style>
"""
st.markdown(GLOBAL_CSS, unsafe_allow_html=True)

# ============ RENDER MOVIE GRID ============
def render_movie_grid(movies_list, key_prefix="movie", columns=5):
    """Consistent movie card grid for all displays"""
    if not movies_list:
        st.info("No movies to show.")
        return
    
    for row_start in range(0, len(movies_list), columns):
        row = movies_list[row_start:row_start+columns]
        cols = st.columns(columns)
        for i, movie in enumerate(row):
            with cols[i]:
                # 1. Clickable poster with hover overlay
                poster_url = fetch_poster(movie['movie_id'])
                tmdb_url = f"https://www.themoviedb.org/movie/{movie['movie_id']}"
                st.markdown(
                    f'''<div class="poster-wrapper">
                        <a href="{tmdb_url}" target="_blank">
                            <img src="{poster_url}" class="movie-poster-img">
                            <div class="poster-overlay">
                                <div class="play-btn">▶</div>
                            </div>
                        </a>
                    </div>''',
                    unsafe_allow_html=True
                )
                
                # 2. Title (truncated, tooltip)
                title_display = movie['title'][:22] + ('...' if len(movie['title']) > 22 else '')
                st.markdown(
                    f"<div class='movie-title' title='{movie['title']}'>{title_display}</div>",
                    unsafe_allow_html=True
                )
                
                # 3. Rating + year
                vote_avg = movie.get('vote_average', 0)
                release_year = movie.get('release_year', '')
                st.markdown(
                    f"<div class='movie-meta'>⭐ {vote_avg:.1f} &nbsp;|&nbsp; 📅 {release_year}</div>",
                    unsafe_allow_html=True
                )
                
                # 4. Genre pills (always 2 slots for alignment)
                genres = movie.get('genres', [])
                genre_display = genres[:2] if genres else []
                pills = ''.join([f'<span class="genre-pill">{g}</span>' for g in genre_display])
                empty_pills = ''.join([f'<span class="genre-pill" style="opacity:0;">x</span>' for _ in range(2 - len(genre_display))])
                st.markdown(f"<div style='margin:4px 0;min-height:26px;'>{pills}{empty_pills}</div>", unsafe_allow_html=True)
                
                # Spacer for alignment
                st.markdown("<div style='min-height: 8px;'></div>", unsafe_allow_html=True)
                
                # 5. Watch button or watched badge
                if movie['movie_id'] in st.session_state.get('watched_movies', set()):
                    st.markdown(
                        "<div style='text-align:center;color:#22c55e;font-size:0.8rem;padding:6px 0;'>✓ Watched</div>",
                        unsafe_allow_html=True
                    )
                else:
                    if st.button("+ Watch", key=f"{key_prefix}_{movie['movie_id']}", use_container_width=True):
                        if st.session_state.user:
                            add_to_history(st.session_state.user['id'], movie['movie_id'], movie['title'])
                            st.session_state.watched_movies.add(movie['movie_id'])
                            st.toast(f"Added '{movie['title']}' to history!", icon="🎬")

# ============ SIDEBAR ============
def render_sidebar():
    """Sidebar with user info, logout, genre filter, and recommender options"""
    with st.sidebar:
        username = st.session_state.user['username']
        history_count = len(st.session_state.get('watched_movies', set()))
        
        # Get user profile for avatar
        user_profile = get_user_profile(st.session_state.user['id'])
        avatar_url = user_profile.get('avatar_url', '')
        
        # Display avatar - profile picture or letter
        if avatar_url and (avatar_url.startswith('http') or avatar_url.startswith('data:')):
            st.markdown(
                f"""
                <div style='display:flex;align-items:center;gap:12px;
                            padding:12px;border:1px solid #1a1a1a;
                            border-radius:10px;background:#0a0a0a;'>
                  <img src="{avatar_url}" style='width:44px;height:44px;border-radius:50%;object-fit:cover;'>
                  <div>
                    <div style='font-weight:700;'>{username}</div>
                    <div style='color:#a3a3a3;font-size:0.85rem;'>
                      {history_count} watched
                    </div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            avatar_letter = username[0].upper()
            st.markdown(
                f"""
                <div style='display:flex;align-items:center;gap:12px;
                            padding:12px;border:1px solid #1a1a1a;
                            border-radius:10px;background:#0a0a0a;'>
                  <div style='width:44px;height:44px;border-radius:50%;
                              background:#ef4444;color:#fff;
                              display:flex;align-items:center;justify-content:center;
                              font-weight:700;font-size:1.1rem;'>{avatar_letter}</div>
                  <div>
                    <div style='font-weight:700;'>{username}</div>
                    <div style='color:#a3a3a3;font-size:0.85rem;'>
                      {history_count} watched
                    </div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        
        st.write("")
        if st.button("Log out", key="sidebar-logout", use_container_width=True):
            st.session_state.user = None
            st.session_state.logged_in = False
            st.session_state.watched_loaded = False
            st.session_state.watched_movies = set()
            st.session_state.show_recommender = False
            st.session_state.search_movie = None
            st.session_state.recommendations = []
            st.session_state.active_genres = []
            st.session_state.rec_results = []
            st.session_state.rec_movie = None
            try:
                del cookies['user_id']
                del cookies['username']
                cookies.save()
            except:
                pass
            st.rerun()
        
        st.divider()
        
        # Top Rated button
        if st.button("⭐ Top Rated Movies", key="top_rated_btn", use_container_width=True):
            st.session_state.active_genres = []
            st.session_state.sort_by = 'rating'
            st.session_state.current_page = 1
            st.rerun()
        
        # Genre filter - single selection radio
        with st.expander("🎯 Filter by Genre"):
            genre_options = ["All"] + ALL_GENRES
            selected = st.radio("", genre_options, key="sidebar_genre_radio", label_visibility="collapsed")
            active = [] if selected == "All" else [selected]
            if active != st.session_state.get('active_genres', []):
                st.session_state.active_genres = active
                st.session_state.current_page = 1
                st.rerun()
        
        st.divider()

# ============ LOGIN PAGE ============
def show_login():
    # Hide sidebar on login page
    st.markdown("""
    <style>
    section[data-testid="stSidebar"] { display: none !important; }
    .block-container { padding-top: 2rem !important; }
    </style>
    """, unsafe_allow_html=True)
    
    # Animated dots background - pure upward animation
    import random as _r
    _r.seed(42)
    dot_styles = ""
    for i in range(30):
        left = _r.randint(0, 100)
        size = _r.randint(4, 14)
        duration = _r.randint(6, 16)
        delay = _r.randint(0, 10)
        dot_styles += f".dot-{i}{{left:{left}%;width:{size}px;height:{size}px;animation-duration:{duration}s;animation-delay:{delay}s;}}"
    dots_html = "".join([f"<div class='dot dot-{i}'></div>" for i in range(30)])
    st.markdown(f"<style>{dot_styles}</style><div class='dots-bg'>{dots_html}</div>", unsafe_allow_html=True)
    
    # Center content
    _, center, _ = st.columns([1, 2, 1])
    with center:
        st.markdown(
            "<h1 style='text-align:center;color:#ef4444;'>🎬 CineAI</h1>"
            "<p style='text-align:center;color:#a3a3a3;'>"
            "Intelligent Movie Discovery Platform</p>",
            unsafe_allow_html=True,
        )
        login_tab, register_tab = st.tabs(["Sign In", "Create Account"])
        
        with login_tab:
            with st.form("login-form"):
                username = st.text_input("Username", key="login-username", placeholder="Username")
                password = st.text_input("Password", type="password", key="login-password", placeholder="Password")
                submitted = st.form_submit_button("Sign In", use_container_width=True)
                if submitted:
                    user = login_user(username, password)
                    if user:
                        st.session_state.user = user
                        st.session_state.logged_in = True
                        st.session_state.watched_loaded = False
                        try:
                            cookies['user_id'] = str(user['id'])
                            cookies['username'] = user['username']
                            cookies.save()
                        except:
                            pass
                        st.rerun()
                    else:
                        st.error("Invalid credentials")
        
        with register_tab:
            with st.form("register-form"):
                r_username = st.text_input("Username", key="reg-username", placeholder="Username")
                r_email = st.text_input("Email", key="reg-email", placeholder="Email")
                r_password = st.text_input("Password", type="password", key="reg-password", placeholder="Password (min 6)")
                r_confirm = st.text_input("Confirm Password", type="password", key="reg-confirm", placeholder="Confirm password")
                submitted = st.form_submit_button("Create Account", use_container_width=True)
                if submitted:
                    if r_password != r_confirm:
                        st.error("Passwords don't match")
                    elif len(r_password) < 6:
                        st.error("Password too short")
                    else:
                        result = register_user(r_username, r_email, r_password)
                        if result['success']:
                            st.success("Account created! Please sign in.")
                        else:
                            st.error(result['error'])

# ============ DISCOVER PAGE ============
def show_discover_page():
    # Welcome header
    st.markdown(
        f"<h2 style='color:#ef4444;margin-bottom:0;'>Welcome back, {st.session_state.user['username']}</h2>"
        "<p style='color:#a3a3a3;margin-top:4px;'>Discover your next cinematic journey</p>",
        unsafe_allow_html=True
    )
    
    # Genre-filtered movies
    gen = st.session_state.get('active_genres', [])
    st.markdown(f"### {'Filtered Movies' if gen else 'All Movies'}")
    
    genre_movies = get_movies_by_genre(gen)
    
    if not genre_movies:
        st.warning("No movies found.")
        return
    
    # Pagination
    items_per_page = 20
    total_pages = (len(genre_movies) + items_per_page - 1) // items_per_page
    
    if st.session_state.current_page > total_pages:
        st.session_state.current_page = 1
    
    start_idx = (st.session_state.current_page - 1) * items_per_page
    end_idx = min(start_idx + items_per_page, len(genre_movies))
    page_movies = genre_movies[start_idx:end_idx]
    
    render_movie_grid(page_movies, key_prefix="disc")
    
    # Pagination at bottom - centered with scroll to top
    st.markdown("<br>", unsafe_allow_html=True)
    prev_col, info_col, next_col = st.columns([1, 2, 1])
    with prev_col:
        if st.button("← Previous", disabled=(st.session_state.current_page == 1), key="prev_btn", use_container_width=True):
            st.session_state.current_page -= 1
            st.markdown("<script>window.scrollTo(0, 0);</script>", unsafe_allow_html=True)
            st.rerun()
    with info_col:
        st.markdown(
            f"<p style='text-align:center;color:#a3a3a3;'>"
            f"Page {st.session_state.current_page} of {total_pages}</p>",
            unsafe_allow_html=True
        )
    with next_col:
        if st.button("Next →", disabled=(st.session_state.current_page == total_pages), key="next_btn", use_container_width=True):
            st.session_state.current_page += 1
            st.markdown("<script>window.scrollTo(0, 0);</script>", unsafe_allow_html=True)
            st.rerun()
    
    # Movie Request section
    st.divider()
    with st.expander("🎬 Request a Movie"):
        st.caption("Can't find a movie? Request it and we'll add it!")
        req_name = st.text_input("Movie name", placeholder="Enter the movie you want", key="req_name")
        req_msg = st.text_area("Additional info (optional)", placeholder="Year, director, any details...", height=80, key="req_msg")
        if st.button("Submit Request", key="submit_req", use_container_width=True):
            if req_name.strip():
                success = submit_movie_request(
                    st.session_state.user['id'],
                    st.session_state.user['username'],
                    req_name.strip(),
                    req_msg.strip()
                )
                if success:
                    st.success("✅ Request submitted! We'll review it soon.")
                else:
                    st.error("Failed to submit. Please try again.")
            else:
                st.warning("Please enter a movie name.")

# ============ PROFILE PAGE ============
def show_profile_page():
    st.markdown("<h2 style='color:#ef4444;'>Profile Overview</h2>", unsafe_allow_html=True)
    
    user_profile = get_user_profile(st.session_state.user['id'])
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        avatar_url = user_profile.get('avatar_url', '')
        if avatar_url and avatar_url.startswith('http'):
            st.image(avatar_url, width=120)
        elif avatar_url and avatar_url.startswith('data:'):
            st.markdown(
                f'<img src="{avatar_url}" style="width:120px;height:120px;border-radius:50%;object-fit:cover;">',
                unsafe_allow_html=True
            )
        else:
            letter = st.session_state.user['username'][0].upper()
            st.markdown(
                f'<div style="width:120px;height:120px;border-radius:50%;background:#ef4444;'
                f'display:flex;align-items:center;justify-content:center;font-size:48px;'
                f'color:#ffffff;font-weight:700;">{letter}</div>',
                unsafe_allow_html=True
            )
        
        with st.expander("Update Avatar"):
            uploaded = st.file_uploader("Upload Profile Picture", type=["jpg","jpeg","png"], key="avatar_upload")
            if uploaded:
                img_bytes = uploaded.read()
                b64 = base64.b64encode(img_bytes).decode()
                ext = uploaded.name.split('.')[-1]
                data_url = f"data:image/{ext};base64,{b64}"
                
                col_btn1, col_btn2 = st.columns(2)
                with col_btn1:
                    if st.button("Save Picture", key="save_avatar", use_container_width=True):
                        update_profile(st.session_state.user['id'], avatar_url=data_url)
                        st.success("Profile picture updated!")
                        st.rerun()
                with col_btn2:
                    if st.button("Clear Picture", key="clear_avatar", use_container_width=True):
                        update_profile(st.session_state.user['id'], avatar_url='')
                        st.success("Profile picture removed!")
                        st.rerun()
            else:
                # Show clear button even when no upload
                if avatar_url:
                    if st.button("🗑️ Clear Profile Picture", key="clear_avatar_only", use_container_width=True):
                        update_profile(st.session_state.user['id'], avatar_url='')
                        st.success("Profile picture removed!")
                        st.rerun()
    
    with col2:
        st.markdown(f"### {user_profile.get('username', st.session_state.user['username'])}")
        st.markdown(f"📧 {user_profile.get('email', 'No email')}")
        
        created_at = user_profile.get('created_at')
        if created_at:
            st.markdown(f"📅 Joined {str(created_at)[:10]}")
        
        current_bio = user_profile.get('bio', '')
        new_bio = st.text_area("Bio", value=current_bio if current_bio else "", height=80, placeholder="Share your movie taste...")
        if st.button("Save Bio", key="save_bio"):
            if update_profile(st.session_state.user['id'], bio=new_bio):
                st.success("Bio updated!")
                st.rerun()
    
    # Stats
    stats = get_user_stats(st.session_state.user['id'])
    if isinstance(stats, dict):
        total = stats.get('total_watched', 0)
        avg = stats.get('avg_rating', 0)
    elif isinstance(stats, tuple):
        total = stats[0] if len(stats) > 0 else 0
        avg = round(stats[1], 1) if len(stats) > 1 and stats[1] else 0
    else:
        total, avg = 0, 0
    
    # Get favorite genre from watch history
    fav_genre = get_favorite_genre(st.session_state.user['id'], movies_df)
    
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            f"<div class='stat-card'><div class='stat-number'>{total}</div>"
            f"<div class='stat-label'>Movies Watched</div></div>",
            unsafe_allow_html=True
        )
    with c2:
        st.markdown(
            f"<div class='stat-card'><div class='stat-number'>{avg}</div>"
            f"<div class='stat-label'>Average Rating</div></div>",
            unsafe_allow_html=True
        )
    with c3:
        st.markdown(
            f"<div class='stat-card'><div class='stat-number'>{fav_genre}</div>"
            f"<div class='stat-label'>Favorite Genre</div></div>",
            unsafe_allow_html=True
        )

# ============ HISTORY PAGE ============
def show_history_page():
    st.markdown("<h2 style='color:#ef4444;'>Watch History</h2>", unsafe_allow_html=True)
    
    col1, col2 = st.columns([3, 1])
    with col2:
        rating_filter = st.selectbox("Filter by rating", ["All", "Unrated", "1★", "2★", "3★", "4★", "5★"])
    
    if rating_filter == "All":
        history = get_user_history(st.session_state.user['id'], rating_filter=None)
    elif rating_filter == "Unrated":
        history = get_user_history(st.session_state.user['id'], rating_filter=None)
        history = [h for h in history if not h.get('rating')]
    else:
        star_value = int(rating_filter[0])
        history = get_user_history(st.session_state.user['id'], rating_filter=star_value)
    
    if not history:
        st.info("✨ Your watch history is empty. Start exploring movies and click '+ Watch' to build your collection!")
        return
    
    st.caption(f"Found {len(history)} movies")
    
    for movie in history:
        col1, col2, col3, col4 = st.columns([1, 3, 2, 1])
        
        with col1:
            poster = fetch_poster(movie['movie_id'])
            st.image(poster, width=80)
        
        with col2:
            st.markdown(f"**{movie['movie_title']}**")
            st.caption(f"Watched on {movie['watched_at'][:10]}")
        
        with col3:
            current_rating = movie.get('rating', 0) or 0
            new_rating = st.select_slider(
                "",
                options=[0, 1, 2, 3, 4, 5],
                value=current_rating,
                key=f"rate_{movie['movie_id']}",
                label_visibility="collapsed"
            )
            if new_rating != current_rating:
                if new_rating > 0:
                    update_rating(st.session_state.user['id'], movie['movie_id'], new_rating)
                    st.rerun()
        
        with col4:
            if st.button("🗑️ Remove", key=f"del_{movie['movie_id']}"):
                delete_from_history(st.session_state.user['id'], movie['movie_id'])
                st.session_state.watched_movies.discard(movie['movie_id'])
                st.rerun()
        
        st.divider()

# ============ RECOMMENDER PAGE ============
def show_recommender_page():
    st.markdown("<h2 style='color:#ef4444;'>🤖 AI Movie Recommender</h2>", unsafe_allow_html=True)
    st.caption("Select a movie and get AI-powered recommendations")
    
    movie_titles = sorted([t for t in movies_df['title'].tolist() if isinstance(t, str)])
    search_movie = st.selectbox("Search for a movie", ["—"] + movie_titles, key="rec_search", index=0)
    
    top_k = st.slider("Number of recommendations", 3, 10, 6, key="rec_top_k")
    
    if st.button("🎬 Get Recommendations", key="get_recs_btn", use_container_width=True):
        if search_movie and search_movie != "—":
            with st.spinner("Finding similar movies..."):
                recs = recommend_by_similarity(search_movie, top_k)
            if recs:
                st.session_state.rec_results = recs
                st.session_state.rec_movie = search_movie
            else:
                st.warning("No recommendations found.")
    
    if st.session_state.get('rec_results'):
        col1, col2 = st.columns([4, 1])
        with col1:
            st.markdown(f"#### Similar to *{st.session_state.get('rec_movie', '')}*")
        with col2:
            if st.button("✕ Clear", key="clear_recs"):
                st.session_state.rec_results = []
                st.session_state.rec_movie = None
                st.rerun()
        render_movie_grid(st.session_state.rec_results, key_prefix="rec")

# ============ MAIN APP ============
def render_main_app():
    """Main app with tabs after login"""
    render_sidebar()
    
    st.markdown(
        "<h1 style='color:#ef4444;margin-bottom:0;'>🎬 CineAI</h1>",
        unsafe_allow_html=True
    )
    
    tabs = st.tabs(["🎬 Discover", "👤 Profile", "📜 History", "🤖 Recommender"])
    
    with tabs[0]:
        show_discover_page()
    with tabs[1]:
        show_profile_page()
    with tabs[2]:
        show_history_page()
    with tabs[3]:
        show_recommender_page()

if st.session_state.logged_in:
    load_watched_movies()
    render_main_app()
else:
    show_login()