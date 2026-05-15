# MUST BE THE VERY FIRST THING - NO IMPORTS ABOVE THIS
import streamlit as st
st.set_page_config(
    page_title="CineAI — Movie Recommender",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ALL OTHER IMPORTS COME AFTER set_page_config
import pandas as pd
import numpy as np
import pickle
import requests
import random
from datetime import datetime
from streamlit_cookies_manager import EncryptedCookieManager

# Database functions (existing module)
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

# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------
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

# Initialise DB once
init_db()

# ---------------------------------------------------------------------------
# COOKIES
# ---------------------------------------------------------------------------
cookies = EncryptedCookieManager(
    prefix="cineai_",
    password="cineai_secret_key_2026",
)

# ---------------------------------------------------------------------------
# SESSION STATE
# ---------------------------------------------------------------------------
if 'user_id' not in st.session_state:
    st.session_state.user_id = None
if 'username' not in st.session_state:
    st.session_state.username = None
if 'page' not in st.session_state:
    st.session_state.page = "Discover"
if 'recommendations' not in st.session_state:
    st.session_state.recommendations = None
if 'page_num' not in st.session_state:
    st.session_state.page_num = 1
if 'watched_movies' not in st.session_state:
    st.session_state.watched_movies = set()

# ---------------------------------------------------------------------------
# GLOBAL CSS — black + red theme, floating dots, hover cards
# ---------------------------------------------------------------------------
GLOBAL_CSS = """
<style>
/* ---------- Base ---------- */
html, body, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
    background-color: #000000 !important;
    color: #f5f5f5 !important;
}
[data-testid="stSidebar"] {
    background-color: #0a0a0a !important;
    border-right: 1px solid #1f1f1f;
}
[data-testid="stSidebar"] * { color: #f5f5f5 !important; }
.block-container { padding-top: 1.5rem; }

h1, h2, h3, h4, h5, h6 { color: #ffffff !important; font-family: 'Helvetica Neue', sans-serif; }
p, span, label, div { color: #e5e5e5; }

/* ---------- Buttons ---------- */
.stButton > button {
    background: linear-gradient(135deg, #ef4444 0%, #b91c1c 100%);
    color: #ffffff !important;
    border: none;
    border-radius: 8px;
    padding: 0.55rem 1.25rem;
    font-weight: 600;
    transition: transform .15s ease, box-shadow .15s ease, filter .15s ease;
    box-shadow: 0 4px 14px rgba(239, 68, 68, 0.25);
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 22px rgba(239, 68, 68, 0.55);
    filter: brightness(1.05);
}
.stButton > button:active { transform: translateY(0); }

/* ---------- Inputs ---------- */
.stTextInput > div > div > input,
.stTextArea textarea,
.stSelectbox > div > div,
.stMultiSelect > div > div {
    background-color: #111111 !important;
    color: #ffffff !important;
    border: 1px solid #2a2a2a !important;
    border-radius: 8px !important;
}
.stTextInput > div > div > input:focus,
.stTextArea textarea:focus {
    border-color: #ef4444 !important;
    box-shadow: 0 0 0 2px rgba(239, 68, 68, .25) !important;
}

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab-list"] { gap: 0.5rem; background-color: transparent; }
.stTabs [data-baseweb="tab"] {
    background-color: #111111;
    color: #cccccc;
    border-radius: 8px 8px 0 0;
    padding: 0.6rem 1.2rem;
    border: 1px solid #1f1f1f;
}
.stTabs [aria-selected="true"] {
    background-color: #ef4444 !important;
    color: #ffffff !important;
    border-color: #ef4444 !important;
}

/* ---------- Movie Card ---------- */
.movie-card {
    background-color: #0c0c0c;
    border: 1px solid #1f1f1f;
    border-radius: 14px;
    overflow: hidden;
    transition: transform .25s ease, box-shadow .25s ease, border-color .25s ease;
    margin-bottom: 1rem;
    height: 100%;
    display: flex;
    flex-direction: column;
}
.movie-card:hover {
    transform: translateY(-6px);
    border-color: #ef4444;
    box-shadow: 0 12px 30px rgba(239, 68, 68, 0.35);
}
.movie-card a { display: block; text-decoration: none; }
.movie-poster {
    width: 100%;
    aspect-ratio: 2 / 3;
    object-fit: cover;
    border-bottom: 1px solid #1f1f1f;
}
.movie-card .meta { padding: 0.75rem; flex: 1; display: flex; flex-direction: column; }
.movie-title {
    color: #ffffff; font-weight: 700; font-size: 0.85rem;
    margin: 0 0 0.25rem 0; line-height: 1.3;
    display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
    min-height: 2.2em;
}
.movie-sub { color: #a3a3a3; font-size: 0.7rem; margin-bottom: 0.4rem; }
.rating-badge { color: #fbbf24; font-weight: 600; }
.genre-pills { display: flex; flex-wrap: wrap; gap: 4px; margin: 0.5rem 0; }
.genre-pill {
    background-color: #1a1a1a; color: #ef4444; border: 1px solid #2a2a2a;
    padding: 2px 8px; border-radius: 999px; font-size: 0.6rem;
}
.watch-btn-container { margin-top: auto; }

/* ---------- Stat Cards ---------- */
.stat-card {
    background: linear-gradient(135deg, #111111 0%, #0a0a0a 100%);
    border: 1px solid #1f1f1f;
    border-left: 4px solid #ef4444;
    border-radius: 12px;
    padding: 1.25rem;
    text-align: left;
}
.stat-card .label { color: #a3a3a3; font-size: .8rem; text-transform: uppercase; letter-spacing: .08em; }
.stat-card .value { color: #ffffff; font-size: 1.8rem; font-weight: 800; margin-top: .3rem; }

/* ---------- Avatar ---------- */
.avatar {
    width: 64px; height: 64px; border-radius: 50%;
    background: linear-gradient(135deg, #ef4444 0%, #7f1d1d 100%);
    display: flex; align-items: center; justify-content: center;
    color: #fff; font-size: 1.6rem; font-weight: 800; margin: 0 auto .5rem auto;
    box-shadow: 0 6px 16px rgba(239,68,68,.35);
}

/* ---------- Login background dots ---------- */
.login-wrap { position: relative; min-height: 80vh; }
.dots-bg {
    position: fixed; inset: 0; overflow: hidden; z-index: 0; pointer-events: none;
}
.dot {
    position: absolute; border-radius: 50%; opacity: .55;
    background: radial-gradient(circle, #ef4444 0%, #7f1d1d 60%, transparent 100%);
    animation: floatDot linear infinite;
    filter: blur(.5px);
}
@keyframes floatDot {
    0%   { transform: translate(0,0)        scale(1);   opacity: .15; }
    50%  { transform: translate(20px,-30px) scale(1.15); opacity: .65; }
    100% { transform: translate(0,0)        scale(1);   opacity: .15; }
}
.login-card {
    position: relative; z-index: 1;
    max-width: 460px; margin: 4rem auto; padding: 2.25rem 2rem;
    background: rgba(10,10,10,.85);
    backdrop-filter: blur(14px);
    border: 1px solid #1f1f1f; border-radius: 18px;
    box-shadow: 0 20px 60px rgba(239,68,68,.18);
}
.login-title {
    color: #ffffff; font-size: 2.2rem; font-weight: 900; text-align: center;
    margin-bottom: .25rem; letter-spacing: -.02em;
}
.login-title span { color: #ef4444; }
.login-sub {
    color: #a3a3a3; text-align: center; margin-bottom: 1.5rem; font-size: .95rem;
}

/* Hide default Streamlit chrome */
#MainMenu, footer { visibility: hidden; }
</style>
"""
st.markdown(GLOBAL_CSS, unsafe_allow_html=True)


def render_floating_dots():
    """Inject 35 floating dots for the login background."""
    dots_html = ['<div class="dots-bg">']
    for i in range(35):
        size = random.randint(8, 70)
        top = random.uniform(0, 100)
        left = random.uniform(0, 100)
        dur = random.uniform(6, 16)
        delay = random.uniform(0, 8)
        dots_html.append(
            f'<div class="dot" style="width:{size}px;height:{size}px;'
            f'top:{top:.1f}%;left:{left:.1f}%;'
            f'animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s;"></div>'
        )
    dots_html.append("</div>")
    st.markdown("".join(dots_html), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# DATA LOADING
# ---------------------------------------------------------------------------
@st.cache_resource
def load_artifacts():
    """Load movie dataframe and similarity matrix from pickle files."""
    movies_df = pd.read_pickle("./artifacts/movies_complete.pkl")
    with open("./artifacts/similarity.pkl", "rb") as f:
        similarity = pickle.load(f)
    
    # DEBUG: Print similarity matrix info in sidebar
    st.sidebar.write(f"📊 Similarity matrix shape: {similarity.shape}")
    st.sidebar.write(f"🎬 Movies in dataframe: {len(movies_df)}")
    
    # Test if similarity works for Batman
    batman_idx = movies_df[movies_df["title"].str.contains("Batman", case=False)].index
    if len(batman_idx) > 0:
        st.sidebar.write(f"✅ Batman index: {batman_idx[0]}")
        st.sidebar.write(f"📈 Top similarity score: {similarity[batman_idx[0]].max():.4f}")
    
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
    
    # Remove duplicate movies (same title, keep highest rated)
    movies_df = movies_df.sort_values('vote_average', ascending=False).drop_duplicates(subset=['title'], keep='first')
    
    return movies_df, similarity


@st.cache_data(show_spinner=False, ttl=86400)
def fetch_poster(movie_id: int) -> str:
    """Fetch poster URL from TMDB. Falls back to placeholder."""
    try:
        url = f"{TMDB_BASE_URL}/{movie_id}?api_key={TMDB_API_KEY}"
        r = requests.get(url, timeout=6)
        if r.status_code == 200:
            data = r.json()
            poster_path = data.get("poster_path")
            if poster_path:
                return f"{POSTER_BASE}{poster_path}"
    except Exception:
        pass
    return PLACEHOLDER_POSTER


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------
def get_year(release_date) -> str:
    if pd.isna(release_date) or release_date is None or release_date == "":
        return "—"
    try:
        return str(pd.to_datetime(release_date).year)
    except Exception:
        return str(release_date)[:4] if release_date else "—"


def get_genres_list(value) -> list:
    """Normalise genres into a list of strings."""
    if value is None:
        return []
    if isinstance(value, list):
        return [str(g)[:12] for g in value if g]
    return []


def render_movie_card(row, idx_counter):
    """Render a single movie card with unique key for each button."""
    movie_id = int(row["movie_id"])
    title = str(row["title"])
    year = get_year(row.get("release_date"))
    rating = row.get("vote_average", 0) or 0
    try:
        rating = float(rating)
    except Exception:
        rating = 0.0
    
    genres = get_genres_list(row.get("genres"))[:2]
    poster = fetch_poster(movie_id)
    tmdb_link = f"{TMDB_PAGE_URL}/{movie_id}"

    # Check if already watched
    is_watched = movie_id in st.session_state.watched_movies
    
    # Generate unique key using movie_id + timestamp + random
    unique_key = f"watch_{movie_id}_{idx_counter}_{random.randint(10000, 99999)}"
    
    pills = "".join([f'<span class="genre-pill">{g}</span>' for g in genres])
    
    card_html = f"""
    <div class="movie-card">
        <a href="{tmdb_link}" target="_blank" rel="noopener noreferrer">
            <img class="movie-poster" src="{poster}" alt="{title}" />
        </a>
        <div class="meta">
            <div class="movie-title" title="{title}">{title[:35]}</div>
            <div class="movie-sub"><span class="rating-badge">⭐ {rating:.1f}</span> &nbsp;•&nbsp; {year}</div>
            <div class="genre-pills">{pills}</div>
        </div>
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)
    
    # Watch button with unique key
    if is_watched:
        st.markdown('<div class="watch-btn-container"><div style="background:#22c55e;color:white;border-radius:8px;padding:0.45rem;text-align:center;font-size:0.75rem;">✓ Watched</div></div>', unsafe_allow_html=True)
    else:
        if st.button("Watch", key=unique_key, use_container_width=True):
            add_to_history(st.session_state.user_id, movie_id, title)
            st.session_state.watched_movies.add(movie_id)
            st.success(f"✅ Added '{title}' to your history!")
            st.rerun()


def render_movie_grid(df, key_prefix: str = "grid"):
    """Render a 5-column responsive grid of movies."""
    if df is None or len(df) == 0:
        st.info("No movies to show.")
        return
    
    cols_per_row = 5
    counter = 0
    for i in range(0, len(df), cols_per_row):
        cols = st.columns(cols_per_row, gap="small")
        for j in range(cols_per_row):
            idx = i + j
            if idx >= len(df):
                break
            with cols[j]:
                render_movie_card(df.iloc[idx], f"{key_prefix}_{idx}_{counter}")
                counter += 1


def recommend_similar(movies_df, similarity, title: str, n: int = 6):
    """Return top-n similar movies using cosine similarity matrix."""
    # Find the movie index
    movie_row = movies_df[movies_df["title"] == title]
    if movie_row.empty:
        st.warning(f"Movie '{title}' not found in database")
        return pd.DataFrame()
    
    idx = movie_row.index[0]
    
    # Verify similarity matrix is valid
    if similarity is None or len(similarity) == 0:
        st.warning("Similarity matrix not loaded properly")
        return pd.DataFrame()
    
    # Get similarity scores for this movie
    sim_scores = list(enumerate(similarity[idx]))
    
    # Sort by similarity score (highest first)
    sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
    
    # Get top n+1 (skip the first one which is the movie itself)
    sim_scores = sim_scores[1:n+1]
    
    # Get movie indices
    movie_indices = [i[0] for i in sim_scores]
    
    # Return the similar movies
    return movies_df.iloc[movie_indices].reset_index(drop=True)
# ---------------------------------------------------------------------------
# RESTORE LOGIN FROM COOKIES
# ---------------------------------------------------------------------------
if "user_id" not in st.session_state or st.session_state.user_id is None:
    if cookies.ready():
        cookie_uid = cookies.get("user_id")
        if cookie_uid:
            try:
                st.session_state.user_id = int(cookie_uid)
                st.session_state.username = cookies.get("username") or "User"
            except (ValueError, TypeError):
                pass


# ---------------------------------------------------------------------------
# AUTH PAGE
# ---------------------------------------------------------------------------
def login_page():
    render_floating_dots()
    st.markdown('<div class="login-wrap">', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="login-card">
            <div class="login-title">Cine<span>AI</span></div>
            <div class="login-sub">Discover movies tailored to your taste.</div>
        """,
        unsafe_allow_html=True,
    )

    tab_login, tab_register = st.tabs(["Sign In", "Create Account"])

    with tab_login:
        with st.form("login_form", clear_on_submit=False):
            username = st.text_input("Username", placeholder="Enter your username", key="login_username")
            password = st.text_input("Password", type="password", placeholder="••••••••", key="login_pw")
            submitted = st.form_submit_button("Sign In", use_container_width=True)
            if submitted:
                if not username or not password:
                    st.error("Please fill in all fields.")
                else:
                    user = login_user(username, password)
                    if user:
                        st.session_state.user_id = user["id"]
                        st.session_state.username = user["username"]
                        # Refresh watched movies
                        history = get_user_history(st.session_state.user_id)
                        st.session_state.watched_movies = {h["movie_id"] for h in history}
                        if cookies.ready():
                            cookies["user_id"] = str(user["id"])
                            cookies["username"] = str(user["username"])
                            cookies.save()
                        st.success("Signed in! Loading your dashboard...")
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")

    with tab_register:
        with st.form("register_form", clear_on_submit=False):
            r_username = st.text_input("Username", key="reg_user")
            r_email = st.text_input("Email", key="reg_email")
            r_password = st.text_input("Password", type="password", key="reg_pw")
            r_confirm = st.text_input("Confirm password", type="password", key="reg_pw2")
            submitted = st.form_submit_button("Create Account", use_container_width=True)
            if submitted:
                if not all([r_username, r_email, r_password, r_confirm]):
                    st.error("Please fill in all fields.")
                elif r_password != r_confirm:
                    st.error("Passwords do not match.")
                elif len(r_password) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    result = register_user(r_username, r_email, r_password)
                    if result["success"]:
                        st.success("Account created! Please sign in.")
                    else:
                        st.error(result["error"])

    st.markdown("</div></div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------------------------
def render_sidebar():
    user = get_user_by_id(st.session_state.user_id)
    username = user["username"] if user else st.session_state.get("username", "User")
    initial = (username[:1] or "U").upper()

    stats = get_user_stats(st.session_state.user_id)
    watched = stats.get("total_watched", 0)

    with st.sidebar:
        st.markdown(f'<div class="avatar">{initial}</div>', unsafe_allow_html=True)
        st.markdown(f"<h3 style='text-align:center;margin:0'>{username}</h3>", unsafe_allow_html=True)
        st.markdown(f"<p style='text-align:center;color:#a3a3a3;margin-top:.25rem'>🎬 {watched} watched</p>", unsafe_allow_html=True)
        st.divider()
        st.caption("Navigate using the top bar.")
        st.divider()
        if st.button("Sign Out", use_container_width=True, key="sidebar_logout"):
            if cookies.ready():
                cookies["user_id"] = ""
                cookies["username"] = ""
                cookies.save()
            st.session_state.user_id = None
            st.session_state.username = None
            st.session_state.recommendations = None
            st.session_state.watched_movies = set()
            st.rerun()


# ---------------------------------------------------------------------------
# TOP NAV
# ---------------------------------------------------------------------------
def render_top_nav():
    nav_items = ["Discover", "Profile", "History", "Preferences"]
    cols = st.columns(len(nav_items))
    for i, item in enumerate(nav_items):
        with cols[i]:
            if st.button(item, key=f"nav_{item}", use_container_width=True):
                st.session_state.page = item
                st.rerun()
    st.markdown("<hr style='border-color:#1f1f1f;margin-top:.25rem'/>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# DISCOVER PAGE
# ---------------------------------------------------------------------------
def discover_page(movies_df, similarity):
    st.markdown("## 🎯 Discover Movies")
    st.caption("Find movies similar to ones you love, or browse the catalogue.")

    # Similar movie search
    with st.container():
        c1, c2, c3 = st.columns([3, 1, 1])
        with c1:
            titles = sorted(movies_df["title"].dropna().unique().tolist())
            chosen = st.selectbox("Find similar movies", options=[""] + titles, index=0, key="similar_search")
        with c2:
            n_recs = st.slider("Count", 3, 10, 5, key="rec_count")
        with c3:
            st.write("")
            st.write("")
            find_clicked = st.button("Find", use_container_width=True, key="find_btn")

    if find_clicked and chosen:
        recs = recommend_similar(movies_df, similarity, chosen, n_recs)
        st.session_state.recommendations = recs

    if st.session_state.get("recommendations") is not None and len(st.session_state.recommendations) > 0:
        st.markdown(f"### ✨ Because you picked *{chosen}*")
        if st.button("Clear Recommendations", key="clear_recs"):
            st.session_state.recommendations = None
            st.rerun()
        render_movie_grid(st.session_state.recommendations, key_prefix="recs")
        st.markdown("---")

    # Based on Your Taste
    prefs = get_preferences(st.session_state.user_id)
    fav_genres = prefs.get("preferred_genres", []) if prefs else []
    
    if fav_genres:
        st.markdown("### 💡 Based on Your Taste")
        st.caption(f"Picked from: {', '.join(fav_genres[:5])}")
        
        def has_fav_genre(genre_list):
            return any(g in fav_genres for g in genre_list)
        
        mask = movies_df["genres"].apply(has_fav_genre)
        taste_df = movies_df[mask].copy()
        if "weighted_score" in taste_df.columns:
            taste_df = taste_df.sort_values("weighted_score", ascending=False)
        taste_df = taste_df.head(10).reset_index(drop=True)
        if len(taste_df) > 0:
            render_movie_grid(taste_df, key_prefix="taste")
        st.markdown("---")

    # Browse with filters + pagination
    st.markdown("### 🎬 Browse Catalogue")
    fc1, fc2 = st.columns([1, 3])
    with fc1:
        genre_filter = st.selectbox("Genre", ["All"] + ALL_GENRES, key="genre_filter")

    filtered = movies_df.copy()
    if genre_filter != "All":
        filtered = filtered[filtered["genres"].apply(lambda g: genre_filter in g)]
    
    if "weighted_score" in filtered.columns:
        filtered = filtered.sort_values("weighted_score", ascending=False)
    filtered = filtered.reset_index(drop=True)

    per_page = 20
    total = len(filtered)
    total_pages = max(1, (total + per_page - 1) // per_page)
    
    if st.session_state.page_num > total_pages:
        st.session_state.page_num = 1

    pcol1, pcol2, pcol3 = st.columns([1, 2, 1])
    with pcol1:
        if st.button("◀ Previous", disabled=st.session_state.page_num <= 1, key="prev_btn", use_container_width=True):
            st.session_state.page_num -= 1
            st.rerun()
    with pcol2:
        st.markdown(f"<p style='text-align:center;margin-top:.5rem'>Page <b style='color:#ef4444'>{st.session_state.page_num}</b> of {total_pages} &nbsp;•&nbsp; {total} movies</p>", unsafe_allow_html=True)
    with pcol3:
        if st.button("Next ▶", disabled=st.session_state.page_num >= total_pages, key="next_btn", use_container_width=True):
            st.session_state.page_num += 1
            st.rerun()

    start = (st.session_state.page_num - 1) * per_page
    end = start + per_page
    render_movie_grid(filtered.iloc[start:end].reset_index(drop=True), key_prefix="browse")


# ---------------------------------------------------------------------------
# PROFILE PAGE
# ---------------------------------------------------------------------------
def profile_page():
    st.markdown("## 👤 Profile")
    user = get_user_by_id(st.session_state.user_id)
    if not user:
        st.error("Could not load profile.")
        return

    username = user["username"]
    email = user["email"]
    join_date = user.get("created_at")
    bio = user.get("bio", "") or ""

    c1, c2 = st.columns([1, 2])
    with c1:
        initial = (username[:1] or "U").upper()
        st.markdown(f'<div class="avatar" style="width:120px;height:120px;font-size:3rem">{initial}</div>', unsafe_allow_html=True)
        st.markdown(f"<h3 style='text-align:center'>{username}</h3>", unsafe_allow_html=True)
        st.markdown(f"<p style='text-align:center;color:#a3a3a3'>{email}</p>", unsafe_allow_html=True)
        if join_date:
            st.markdown(f"<p style='text-align:center;color:#737373'>Joined {str(join_date)[:10]}</p>", unsafe_allow_html=True)

    with c2:
        st.markdown("### About me")
        new_bio = st.text_area("Bio", value=bio, height=140, key="bio_area", label_visibility="collapsed")
        if st.button("Save Bio", key="save_bio"):
            update_profile(st.session_state.user_id, bio=new_bio)
            st.success("Bio updated.")

    st.markdown("---")
    st.markdown("### 📊 Your Stats")
    stats = get_user_stats(st.session_state.user_id)
    watched = stats.get("total_watched", 0)
    avg_rating = stats.get("avg_rating", 0)
    fav_genre = stats.get("favorite_genre", "—")

    s1, s2, s3 = st.columns(3)
    with s1:
        st.markdown(f'<div class="stat-card"><div class="label">Movies Watched</div><div class="value">{watched}</div></div>', unsafe_allow_html=True)
    with s2:
        st.markdown(f'<div class="stat-card"><div class="label">Average Rating</div><div class="value">{avg_rating:.1f} ⭐</div></div>', unsafe_allow_html=True)
    with s3:
        st.markdown(f'<div class="stat-card"><div class="label">Favourite Genre</div><div class="value" style="font-size:1.3rem">{fav_genre}</div></div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# HISTORY PAGE
# ---------------------------------------------------------------------------
def history_page():
    st.markdown("## 🕘 Watch History")

    rating_filter = st.selectbox("Filter by rating", ["All", "5 ⭐", "4 ⭐", "3 ⭐", "2 ⭐", "1 ⭐", "Unrated"], key="hist_filter")

    history = get_user_history(st.session_state.user_id)
    if not history:
        st.info("You haven't watched anything yet. Head to Discover to start.")
        return

    # Apply filter
    filtered_history = []
    for h in history:
        rating = h.get("rating")
        if rating_filter == "Unrated":
            if rating is None or rating == 0:
                filtered_history.append(h)
        elif rating_filter != "All":
            target = int(rating_filter.split()[0])
            if rating == target:
                filtered_history.append(h)
        else:
            filtered_history.append(h)

    if not filtered_history:
        st.info("No movies match this filter.")
        return

    for movie in filtered_history:
        movie_id = movie["movie_id"]
        title = movie["movie_title"]
        rating = movie.get("rating")
        watched_at = movie.get("watched_at")
        date_str = str(watched_at)[:16] if watched_at else "—"
        
        col1, col2, col3, col4, col5 = st.columns([1, 3, 2, 2, 1])
        with col1:
            poster = fetch_poster(movie_id)
            st.markdown(f'<img src="{poster}" style="width:80px;height:120px;object-fit:cover;border-radius:8px" />', unsafe_allow_html=True)
        with col2:
            st.markdown(f"**{title}**")
            st.caption(f"Movie ID: {movie_id}")
        with col3:
            st.caption("Watched")
            st.markdown(date_str)
        with col4:
            current = rating if rating else 0
            options = [0, 1, 2, 3, 4, 5]
            new_rating = st.selectbox(
                "Rating",
                options=options,
                index=options.index(current) if current in options else 0,
                format_func=lambda x: "Unrated" if x == 0 else f"{x} ⭐",
                key=f"rate_{movie_id}_{title[:10]}",
                label_visibility="collapsed",
            )
            if new_rating != current and new_rating > 0:
                update_rating(st.session_state.user_id, movie_id, new_rating)
                st.rerun()
        with col5:
            if st.button("🗑", key=f"del_{movie_id}", help="Remove"):
                delete_from_history(st.session_state.user_id, movie_id)
                st.session_state.watched_movies.discard(movie_id)
                st.rerun()
        st.markdown("<hr style='border-color:#1f1f1f;margin:.25rem 0'/>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# PREFERENCES PAGE
# ---------------------------------------------------------------------------
def preferences_page():
    st.markdown("## ⚙️ Preferences")
    st.caption("Tell us what you love. We'll tune your recommendations.")

    prefs = get_preferences(st.session_state.user_id)
    current = prefs.get("preferred_genres", []) if prefs else []

    selected = st.multiselect("Favourite genres", options=ALL_GENRES, default=[g for g in current if g in ALL_GENRES], key="pref_genres")

    if st.button("Save Preferences", key="save_prefs"):
        update_preferences(st.session_state.user_id, selected, None)
        st.success("Preferences saved!")
        st.rerun()


# ---------------------------------------------------------------------------
# MAIN APP
# ---------------------------------------------------------------------------
def main_app():
    movies_df, similarity = load_artifacts()
    render_sidebar()
    render_top_nav()

    page = st.session_state.get("page", "Discover")
    if page == "Discover":
        discover_page(movies_df, similarity)
    elif page == "Profile":
        profile_page()
    elif page == "History":
        history_page()
    elif page == "Preferences":
        preferences_page()


# ---------------------------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------------------------
if st.session_state.get("user_id"):
    # Refresh watched movies on each load
    history = get_user_history(st.session_state.user_id)
    st.session_state.watched_movies = {h["movie_id"] for h in history}
    main_app()
else:
    login_page()