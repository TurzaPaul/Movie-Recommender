# app.py - COMPLETE WORKING VERSION WITH PERSISTENCE
import streamlit as st

# MUST BE FIRST - Page configuration
st.set_page_config(
    page_title="CineAI — Movie Recommender",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# All imports after set_page_config
import pandas as pd
import numpy as np
import pickle
import requests
import random
from datetime import datetime
from streamlit_cookies_manager import EncryptedCookieManager

# Import your actual database functions
from database import (
    init_db,
    register_user,
    login_user,
    get_user_by_id,
    update_profile,
    add_to_history,
    get_user_history,
    delete_from_history,
    update_rating,
    get_preferences,
    update_preferences,
    get_user_stats,
)

# ============================================================================
# CONFIGURATION
# ============================================================================
TMDB_API_KEY = "e089ececbb34e2f8f727df3c7aa695e4"
TMDB_BASE_URL = "https://api.themoviedb.org/3/movie"
TMDB_PAGE_URL = "https://www.themoviedb.org/movie"
POSTER_BASE = "https://image.tmdb.org/t/p/w500"
PLACEHOLDER_POSTER = "https://placehold.co/500x750/1a1a1a/ef4444?text=No+Poster"

ALL_GENRES = [
    "Action", "Adventure", "Animation", "Comedy", "Crime", "Documentary",
    "Drama", "Family", "Fantasy", "History", "Horror", "Music", "Mystery",
    "Romance", "Science Fiction", "TV Movie", "Thriller", "War", "Western",
]

# ============================================================================
# INITIALIZE DATABASE
# ============================================================================
init_db()

# ============================================================================
# COOKIE MANAGER FOR PERSISTENT LOGIN
# ============================================================================
cookies = EncryptedCookieManager(
    prefix="cineai_",
    password="cineai_secret_key_2026",
)

# ============================================================================
# SESSION STATE
# ============================================================================
if 'user_id' not in st.session_state:
    st.session_state.user_id = None
if 'username' not in st.session_state:
    st.session_state.username = None
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'page' not in st.session_state:
    st.session_state.page = "Discover"
if 'recommendations' not in st.session_state:
    st.session_state.recommendations = None
if 'page_num' not in st.session_state:
    st.session_state.page_num = 1
if 'selected_movie' not in st.session_state:
    st.session_state.selected_movie = None
if 'watched_movies' not in st.session_state:
    st.session_state.watched_movies = set()

# ============================================================================
# RESTORE LOGIN FROM COOKIES
# ============================================================================
if not st.session_state.logged_in and cookies.ready():
    cookie_uid = cookies.get('user_id')
    if cookie_uid:
        try:
            user = get_user_by_id(int(cookie_uid))
            if user:
                st.session_state.user_id = user['id']
                st.session_state.username = user['username']
                st.session_state.logged_in = True
                # Load watched movies
                history = get_user_history(st.session_state.user_id)
                st.session_state.watched_movies = {h['movie_id'] for h in history}
        except (ValueError, TypeError):
            pass

# ============================================================================
# LOAD ARTIFACTS (YOUR ACTUAL DATA)
# ============================================================================
@st.cache_resource
def load_artifacts():
    """Load your actual movie dataframe and similarity matrix."""
    try:
        movies_df = pd.read_pickle("./artifacts/movies_complete.pkl")
        with open("./artifacts/similarity.pkl", "rb") as f:
            similarity = pickle.load(f)
        
        # Handle column naming
        if "genres_list" in movies_df.columns:
            movies_df = movies_df.rename(columns={"genres_list": "genres"})
        
        # Ensure genres is a list
        if "genres" in movies_df.columns:
            movies_df["genres"] = movies_df["genres"].apply(
                lambda x: x if isinstance(x, list) else []
            )
        else:
            movies_df["genres"] = [[] for _ in range(len(movies_df))]
        
        # Remove duplicate movies
        movies_df = movies_df.sort_values('vote_average', ascending=False).drop_duplicates(subset=['title'], keep='first')
        
        # Debug info
        st.sidebar.success(f"✅ Loaded {len(movies_df)} movies")
        st.sidebar.info(f"Similarity matrix: {similarity.shape}")
        
        return movies_df, similarity
    except Exception as e:
        st.error(f"Error loading artifacts: {e}")
        st.stop()

# Load artifacts only once
if 'movies_df' not in st.session_state:
    st.session_state.movies_df, st.session_state.similarity = load_artifacts()

# ============================================================================
# POSTER FETCHING
# ============================================================================
@st.cache_data(show_spinner=False, ttl=86400)
def fetch_poster(movie_id: int) -> str:
    """Fetch poster URL from TMDB API."""
    try:
        url = f"{TMDB_BASE_URL}/{movie_id}?api_key={TMDB_API_KEY}"
        response = requests.get(url, timeout=6)
        if response.status_code == 200:
            data = response.json()
            poster_path = data.get("poster_path")
            if poster_path:
                return f"{POSTER_BASE}{poster_path}"
    except Exception:
        pass
    return PLACEHOLDER_POSTER

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================
def get_year(release_date) -> str:
    """Extract year from release date."""
    if pd.isna(release_date) or release_date is None:
        return "—"
    try:
        return str(pd.to_datetime(release_date).year)
    except Exception:
        return str(release_date)[:4] if release_date else "—"


def recommend_similar(title: str, top_n: int = 6) -> pd.DataFrame:
    """Find similar movies using cosine similarity matrix."""
    movies_df = st.session_state.movies_df
    similarity = st.session_state.similarity
    
    # Find movie index
    movie_row = movies_df[movies_df["title"] == title]
    if movie_row.empty:
        return pd.DataFrame()
    
    idx = movie_row.index[0]
    
    # Get similarity scores
    sim_scores = list(enumerate(similarity[idx]))
    sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
    
    # Skip first (self) and take top_n
    sim_scores = sim_scores[1:top_n+1]
    movie_indices = [i[0] for i in sim_scores]
    
    return movies_df.iloc[movie_indices].reset_index(drop=True)


def filter_by_genre(genre: str, limit: int = None) -> pd.DataFrame:
    """Filter movies by genre."""
    movies_df = st.session_state.movies_df
    
    if genre == "All":
        filtered = movies_df
    else:
        filtered = movies_df[movies_df["genres"].apply(lambda g: genre in g)]
    
    if limit:
        filtered = filtered.head(limit)
    
    return filtered.reset_index(drop=True)


def render_movie_card(row, key_suffix: str = ""):
    """Render a single movie card."""
    movie_id = int(row["movie_id"])
    title = str(row["title"])
    year = get_year(row.get("release_date"))
    rating = float(row.get("vote_average", 0)) or 0.0
    
    # Get genres
    genres = row.get("genres", [])
    if isinstance(genres, str):
        genres = [g.strip() for g in genres.split(",")] if genres else []
    genres = genres[:2]
    
    poster = fetch_poster(movie_id)
    tmdb_url = f"{TMDB_PAGE_URL}/{movie_id}"
    is_watched = movie_id in st.session_state.watched_movies
    
    # Generate unique key
    unique_key = f"watch_{movie_id}_{key_suffix}_{random.randint(10000, 99999)}"
    
    # Genre pills
    genre_html = "".join([f'<span class="genre-pill">{g[:12]}</span>' for g in genres])
    
    # Card HTML
    card_html = f"""
    <div class="movie-card">
        <a href="{tmdb_url}" target="_blank" rel="noopener noreferrer">
            <img src="{poster}" alt="{title}" class="movie-poster">
        </a>
        <div class="movie-info">
            <div class="movie-title" title="{title}">{title[:35]}</div>
            <div class="movie-meta">⭐ {rating:.1f} · {year}</div>
            <div class="genre-pills">{genre_html}</div>
        </div>
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)
    
    # Watch button
    if is_watched:
        st.markdown('<div class="watched-badge">✓ Watched</div>', unsafe_allow_html=True)
    else:
        if st.button("Watch", key=unique_key, use_container_width=True):
            add_to_history(st.session_state.user_id, movie_id, title)
            st.session_state.watched_movies.add(movie_id)
            st.toast(f"✅ Added '{title}' to your history!", icon="✅")
            st.rerun()


def render_movie_grid(df, key_prefix: str = "grid", cols_per_row: int = 5):
    """Render a responsive grid of movie cards."""
    if df is None or len(df) == 0:
        st.info("No movies to show.")
        return
    
    counter = 0
    for i in range(0, len(df), cols_per_row):
        cols = st.columns(cols_per_row, gap="small")
        for j in range(cols_per_row):
            idx = i + j
            if idx >= len(df):
                break
            with cols[j]:
                render_movie_card(df.iloc[idx], f"{key_prefix}_{idx}")
                counter += 1

# ============================================================================
# CSS STYLES
# ============================================================================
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
        width: 10px;
        height: 10px;
        background: #ef4444;
        border-radius: 50%;
        opacity: 0.6;
        animation: floatUp linear infinite;
        box-shadow: 0 0 8px rgba(239, 68, 68, 0.7);
    }
    @keyframes floatUp {
        0%   { transform: translateY(0) translateX(0); opacity: 0; }
        10%  { opacity: 0.7; }
        50%  { transform: translateY(-50vh) translateX(20px); opacity: 0.9; }
        100% { transform: translateY(-110vh) translateX(-20px); opacity: 0; }
    }
</style>
"""
st.markdown(GLOBAL_CSS, unsafe_allow_html=True)

# ============================================================================
# LOGIN PAGE WITH ANIMATED DOTS
# ============================================================================
def login_page():
    # Animated dots background
    dots_html = ['<div class="dots-bg">']
    for i in range(40):
        size = random.randint(4, 15)
        left = random.randint(0, 100)
        duration = random.randint(8, 20)
        delay = random.randint(0, 15)
        dots_html.append(
            f'<div class="dot" style="'
            f'width:{size}px;height:{size}px;'
            f'left:{left}%;'
            f'animation-duration:{duration}s;'
            f'animation-delay:{delay}s;'
            f'"></div>'
        )
    dots_html.append('</div>')
    st.markdown(''.join(dots_html), unsafe_allow_html=True)
    
    # Login card
    st.markdown("""
    <div class="login-card">
        <div class="login-title">Cine<span>AI</span></div>
        <div class="login-sub">Discover movies tailored to your taste</div>
    </div>
    """, unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["Sign In", "Create Account"])
    
    with tab1:
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            submitted = st.form_submit_button("Sign In", use_container_width=True)
            
            if submitted:
                if not username or not password:
                    st.error("Please fill in all fields.")
                else:
                    user = login_user(username, password)
                    if user:
                        st.session_state.user_id = user['id']
                        st.session_state.username = user['username']
                        st.session_state.logged_in = True
                        # Load watched movies
                        history = get_user_history(st.session_state.user_id)
                        st.session_state.watched_movies = {h['movie_id'] for h in history}
                        # Set cookies
                        if cookies.ready():
                            cookies['user_id'] = str(user['id'])
                            cookies['username'] = user['username']
                            cookies.save()
                        st.success("Signed in successfully!")
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")
    
    with tab2:
        with st.form("register_form"):
            reg_username = st.text_input("Username", placeholder="Choose a username")
            reg_email = st.text_input("Email", placeholder="Your email address")
            reg_password = st.text_input("Password", type="password", placeholder="Password (min 6 characters)")
            reg_confirm = st.text_input("Confirm Password", type="password", placeholder="Confirm password")
            submitted = st.form_submit_button("Create Account", use_container_width=True)
            
            if submitted:
                if not all([reg_username, reg_email, reg_password, reg_confirm]):
                    st.error("Please fill in all fields.")
                elif reg_password != reg_confirm:
                    st.error("Passwords do not match.")
                elif len(reg_password) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    result = register_user(reg_username, reg_email, reg_password)
                    if result['success']:
                        st.success("Account created successfully! Please sign in.")
                    else:
                        st.error(result.get('error', 'Registration failed.'))

# ============================================================================
# SIDEBAR
# ============================================================================
def render_sidebar():
    stats = get_user_stats(st.session_state.user_id)
    watched = stats.get('total_watched', 0)
    avatar_letter = (st.session_state.username or "U")[0].upper()
    
    with st.sidebar:
        st.markdown(f'<div class="avatar">{avatar_letter}</div>', unsafe_allow_html=True)
        st.markdown(f"<h3 style='text-align:center;'>{st.session_state.username}</h3>", unsafe_allow_html=True)
        st.markdown(f"<p style='text-align:center;color:#a3a3a3;'>🎬 {watched} watched</p>", unsafe_allow_html=True)
        st.divider()
        
        # Navigation
        nav_items = ["🎬 Discover", "👤 Profile", "📜 History", "⚙️ Preferences"]
        for item in nav_items:
            if st.button(item, key=f"nav_{item}", use_container_width=True):
                st.session_state.page = item.replace("🎬 ", "").replace("👤 ", "").replace("📜 ", "").replace("⚙️ ", "")
                st.rerun()
        
        st.divider()
        if st.button("🚪 Sign Out", use_container_width=True, key="logout_btn"):
            if cookies.ready():
                cookies['user_id'] = ""
                cookies['username'] = ""
                cookies.save()
            st.session_state.user_id = None
            st.session_state.username = None
            st.session_state.logged_in = False
            st.session_state.watched_movies = set()
            st.rerun()

# ============================================================================
# DISCOVER PAGE
# ============================================================================
def discover_page():
    st.markdown("<h1 style='color:#ef4444;'>🎬 Discover Movies</h1>", unsafe_allow_html=True)
    st.caption("Find movies similar to ones you love, or browse our catalogue.")
    
    # Similar movie search
    with st.container():
        col1, col2, col3 = st.columns([3, 1, 1])
        with col1:
            movie_titles = sorted(st.session_state.movies_df['title'].tolist())
            selected = st.selectbox("Find similar movies", [""] + movie_titles, index=0, key="similar_search")
        with col2:
            top_k = st.slider("Number", 3, 12, 6, key="rec_count")
        with col3:
            st.write("")
            st.write("")
            find_btn = st.button("🔍 Find", key="find_btn", use_container_width=True)
        
        if find_btn and selected:
            recs = recommend_similar(selected, top_k)
            st.session_state.recommendations = recs
            st.session_state.selected_movie = selected
    
    # Show recommendations
    if st.session_state.recommendations is not None and len(st.session_state.recommendations) > 0:
        st.markdown(f"### ✨ Similar to '{st.session_state.selected_movie}'")
        col1, col2 = st.columns([4, 1])
        with col2:
            if st.button("Clear Recommendations", key="clear_recs"):
                st.session_state.recommendations = None
                st.session_state.selected_movie = None
                st.rerun()
        render_movie_grid(st.session_state.recommendations, key_prefix="recs")
        st.divider()
    
    # Based on preferences
    prefs = get_preferences(st.session_state.user_id)
    fav_genres = prefs.get('preferred_genres', []) if prefs else []
    
    if fav_genres:
        st.markdown(f"### 💡 Based on Your Taste")
        st.caption(f"Movies matching: {', '.join(fav_genres[:5])}")
        
        def has_genre(genre_list):
            return any(g in fav_genres for g in genre_list)
        
        mask = st.session_state.movies_df['genres'].apply(has_genre)
        taste_df = st.session_state.movies_df[mask].head(10).reset_index(drop=True)
        if len(taste_df) > 0:
            render_movie_grid(taste_df, key_prefix="taste")
        st.divider()
    
    # Browse with filters
    st.markdown("### 🎬 Browse All Movies")
    
    col1, col2 = st.columns([1, 3])
    with col1:
        genre_filter = st.selectbox("Genre", ["All"] + ALL_GENRES, key="genre_filter")
    
    # Filter movies
    if genre_filter == "All":
        filtered_df = st.session_state.movies_df
    else:
        filtered_df = st.session_state.movies_df[
            st.session_state.movies_df['genres'].apply(lambda g: genre_filter in g)
        ]
    
    filtered_df = filtered_df.reset_index(drop=True)
    
    # Pagination
    per_page = 20
    total_movies = len(filtered_df)
    total_pages = max(1, (total_movies + per_page - 1) // per_page)
    
    if st.session_state.page_num > total_pages:
        st.session_state.page_num = 1
    
    # Pagination controls
    col1, col2, col3 = st.columns([1, 2, 1])
    with col1:
        if st.button("← Previous", disabled=(st.session_state.page_num <= 1), key="prev_btn"):
            st.session_state.page_num -= 1
            st.rerun()
    with col2:
        st.markdown(f"<p style='text-align:center;'>Page {st.session_state.page_num} of {total_pages} · {total_movies} movies</p>", unsafe_allow_html=True)
    with col3:
        if st.button("Next →", disabled=(st.session_state.page_num >= total_pages), key="next_btn"):
            st.session_state.page_num += 1
            st.rerun()
    
    # Display movies
    start = (st.session_state.page_num - 1) * per_page
    end = start + per_page
    page_df = filtered_df.iloc[start:end].reset_index(drop=True)
    render_movie_grid(page_df, key_prefix="browse")

# ============================================================================
# PROFILE PAGE
# ============================================================================
def profile_page():
    st.markdown("<h1 style='color:#ef4444;'>👤 My Profile</h1>", unsafe_allow_html=True)
    
    user = get_user_by_id(st.session_state.user_id)
    if not user:
        st.error("Could not load profile.")
        return
    
    stats = get_user_stats(st.session_state.user_id)
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        avatar_letter = (user['username'][:1] or "U").upper()
        st.markdown(f'<div class="avatar" style="width:100px;height:100px;font-size:2rem;">{avatar_letter}</div>', unsafe_allow_html=True)
        st.markdown(f"<h3 style='text-align:center;'>{user['username']}</h3>", unsafe_allow_html=True)
        st.markdown(f"<p style='text-align:center;color:#a3a3a3;'>{user['email']}</p>", unsafe_allow_html=True)
        if user.get('created_at'):
            st.markdown(f"<p style='text-align:center;color:#6b7280;'>Joined {str(user['created_at'])[:10]}</p>", unsafe_allow_html=True)
    
    with col2:
        st.markdown("### About Me")
        current_bio = user.get('bio', '') or ''
        new_bio = st.text_area("Bio", value=current_bio, height=100, placeholder="Tell us about your movie taste...")
        if st.button("Save Bio", key="save_bio"):
            update_profile(st.session_state.user_id, bio=new_bio)
            st.success("Bio updated!")
            st.rerun()
    
    st.markdown("---")
    st.markdown("### 📊 Your Statistics")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-number">{stats.get('total_watched', 0)}</div>
            <div class="stat-label">Movies Watched</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-number">{stats.get('avg_rating', 0)}</div>
            <div class="stat-label">Average Rating</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-number">🎭</div>
            <div class="stat-label">Favorite Genre</div>
        </div>
        """, unsafe_allow_html=True)

# ============================================================================
# HISTORY PAGE
# ============================================================================
def history_page():
    st.markdown("<h1 style='color:#ef4444;'>📜 Watch History</h1>", unsafe_allow_html=True)
    
    rating_filter = st.selectbox("Filter by rating", ["All", "Unrated", "5★", "4★", "3★", "2★", "1★"], key="history_filter")
    
    history = get_user_history(st.session_state.user_id)
    
    if not history:
        st.info("✨ Your watch history is empty. Start exploring movies and click 'Watch'!")
        return
    
    # Apply filter
    filtered = []
    for h in history:
        rating = h.get('rating')
        if rating_filter == "Unrated":
            if rating is None or rating == 0:
                filtered.append(h)
        elif rating_filter != "All":
            target = int(rating_filter[0])
            if rating == target:
                filtered.append(h)
        else:
            filtered.append(h)
    
    if not filtered:
        st.info(f"No movies match the filter '{rating_filter}'.")
        return
    
    st.caption(f"Found {len(filtered)} movies")
    
    for movie in filtered:
        col1, col2, col3, col4 = st.columns([1, 3, 2, 1])
        
        with col1:
            poster = fetch_poster(movie['movie_id'])
            st.image(poster, width=80)
        
        with col2:
            st.markdown(f"**{movie['movie_title']}**")
            if movie.get('watched_at'):
                st.caption(f"Watched: {str(movie['watched_at'])[:16]}")
        
        with col3:
            current_rating = movie.get('rating', 0) or 0
            new_rating = st.select_slider(
                "Rate",
                options=[0, 1, 2, 3, 4, 5],
                value=current_rating,
                format_func=lambda x: "Unrated" if x == 0 else f"{x} ★",
                key=f"rate_{movie['movie_id']}"
            )
            if new_rating != current_rating:
                update_rating(st.session_state.user_id, movie['movie_id'], new_rating)
                st.rerun()
        
        with col4:
            if st.button("🗑️", key=f"del_{movie['movie_id']}", help="Remove from history"):
                delete_from_history(st.session_state.user_id, movie['movie_id'])
                st.session_state.watched_movies.discard(movie['movie_id'])
                st.rerun()
        
        st.divider()

# ============================================================================
# PREFERENCES PAGE
# ============================================================================
def preferences_page():
    st.markdown("<h1 style='color:#ef4444;'>⚙️ Preferences</h1>", unsafe_allow_html=True)
    st.caption("Select your favorite genres to get personalized recommendations.")
    
    prefs = get_preferences(st.session_state.user_id)
    current_genres = prefs.get('preferred_genres', []) if prefs else []
    
    selected = st.multiselect(
        "Your favorite genres",
        options=ALL_GENRES,
        default=current_genres,
        help="Movies matching these genres will appear in 'Based on Your Taste'"
    )
    
    if st.button("💾 Save Preferences", use_container_width=True):
        update_preferences(st.session_state.user_id, selected, None)
        st.success("Preferences saved successfully!")
        st.rerun()

# ============================================================================
# MAIN APP
# ============================================================================
def main_app():
    render_sidebar()
    
    page = st.session_state.get('page', 'Discover')
    
    if page == "Discover":
        discover_page()
    elif page == "Profile":
        profile_page()
    elif page == "History":
        history_page()
    elif page == "Preferences":
        preferences_page()

# ============================================================================
# ENTRY POINT
# ============================================================================
if st.session_state.logged_in:
    main_app()
else:
    login_page()