
# 🎬 Movie Recommender System

A hybrid movie recommendation system combining **TF-IDF**, **FAISS**, **semantic embeddings**, and **weighted rating** for personalized movie suggestions.

## ✨ Features

- 🔍 **Fuzzy Search** - Handles typos and partial matches
- 📊 **Content-Based Filtering** - TF-IDF + FAISS for fast similarity search
- 🧠 **Semantic Search** - Sentence Transformers for deep understanding
- ⭐ **Weighted Rating** - IMDB-style popularity scoring
- 🎯 **Hybrid Recommendations** - Combines multiple strategies
- 🚀 **High Performance** - FAISS indexing for millisecond responses

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   User Input (Movie Title)              │
└─────────────────────┬───────────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────────┐
│              Fuzzy Matching (difflib)                   │
└─────────────────────┬───────────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────────┐
│                    Hybrid Scoring                        │
├───────────────┬───────────────┬─────────────────────────┤
│  TF-IDF/FAISS │  Collaborative │  Weighted Rating        │
│  (65% weight) │  (25% weight)  │  (10% weight)           │
└───────────────┴───────────────┴─────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────────┐
│                   Top-K Recommendations                  │
└─────────────────────────────────────────────────────────┘
```

## 📁 Dataset

- **TMDB 5000** - 4,800+ movies with metadata
  - Credits, keywords, genres, overview
  - Vote averages and vote counts

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| Vectorization | TF-IDF (scikit-learn) |
| Similarity Search | FAISS (Facebook AI Similarity Search) |
| Semantic Embeddings | Sentence-Transformers (all-MiniLM-L6-v2) |
| Data Processing | Pandas, NumPy |
| Web Framework | Streamlit |
| Language | Python 3.10+ |

## 📦 Installation

### 1. Clone the repository

```bash
git clone https://github.com/TurzaPaul/Movie-Recommender.git
cd Movie-Recommender
```

### 2. Create virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Download trained artifacts

Download the pre-trained artifacts from [Google Drive Link] and place them in the `artifacts/` folder:

```
artifacts/
├── movies.pkl              # Movie metadata
├── tfidf_vectorizer.pkl    # TF-IDF vectorizer
├── tfidf_index.faiss       # FAISS index for content search
├── semantic_index.faiss    # FAISS index for semantic search
└── metadata.pkl            # Model configuration
```

### 5. Run the application

```bash
streamlit run app.py
```

## 🚀 Usage

### Python API

```python
from recommend import recommend_movies

# Get recommendations
results = recommend_movies(
    movie_name="Inception",
    top_k=5,
    use_semantic=False,    # True for semantic search
    sim_weight=0.65,       # Similarity weight
    rating_weight=0.35     # Rating weight
)

for rec in results:
    print(f"{rec['title']} - Rating: {rec['vote_average']} - Score: {rec['final_score']:.3f}")
```

### Web Interface

```bash
streamlit run app.py
```

Then open http://localhost:8501 in your browser.

## 📊 Features in Detail

### 🔍 Fuzzy Search
Handles common typos automatically:
- `incepton` → `Inception`
- `dak knight` → `The Dark Knight`
- `avtar` → `Avatar`

### ⭐ Weighted Rating (IMDB Formula)

```
Weighted Rating = (v/(v+m) × R) + (m/(v+m) × C)
```
- `v` = vote count
- `m` = minimum votes required
- `R` = average rating
- `C` = mean rating across all movies

### 🧠 Semantic Search
Uses `all-MiniLM-L6-v2` to understand movie descriptions, not just keywords.

## 📈 Performance

| Metric | Value |
|--------|-------|
| Movies Indexed | 4,805 |
| TF-IDF Features | 10,000 |
| Semantic Dimension | 384 |
| Avg Response Time | <50ms |
| Memory Usage | ~200MB |

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgements

- [TMDB](https://www.themoviedb.org/) for the dataset
- [FAISS](https://github.com/facebookresearch/faiss) for similarity search
- [Sentence-Transformers](https://www.sbert.net/) for semantic embeddings

## 📧 Contact

Turza Paul - [GitHub](https://github.com/TurzaPaul)

---

⭐ If you find this project useful, please give it a star!
```