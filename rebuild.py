import pandas as pd
import numpy as np
import faiss
import pickle
import ast
from sklearn.feature_extraction.text import TfidfVectorizer
from sentence_transformers import SentenceTransformer
from nltk.stem.porter import PorterStemmer
import os

# Load raw data
movies = pd.read_csv('./tmdb_5000_movies.csv')
credits = pd.read_csv('./tmdb_5000_credits.csv')
movies = movies.merge(credits, on='title')
movies = movies[['movie_id','title','overview','genres','keywords','cast','crew','vote_average','vote_count','release_date']]
movies.dropna(inplace=True)
movies.drop_duplicates(subset='movie_id', inplace=True)
movies.reset_index(drop=True, inplace=True)
print(f"Loaded {len(movies)} movies")

def convert(obj):
    try: return [i['name'] for i in ast.literal_eval(obj)]
    except: return []

def convert_cast(obj):
    try: return [i['name'] for i in ast.literal_eval(obj)[:5]]
    except: return []

def fetch_crew(obj):
    try: return [i['name'] for i in ast.literal_eval(obj) if i['job'] in ['Director','Producer']]
    except: return []

movies['genres'] = movies['genres'].apply(convert)
movies['keywords'] = movies['keywords'].apply(convert)
movies['cast'] = movies['cast'].apply(convert_cast)
movies['crew'] = movies['crew'].apply(fetch_crew)
movies['overview'] = movies['overview'].apply(lambda x: x.split() if isinstance(x, str) else [])

for col in ['genres','keywords','cast','crew']:
    movies[col] = movies[col].apply(lambda x: [i.replace(' ','') for i in x])

movies['tags'] = movies['overview'] + movies['genres'] + movies['keywords'] + movies['cast'] + movies['crew']
movies['tags'] = movies['tags'].apply(lambda x: ' '.join(x).lower())

# Weighted rating
C = movies['vote_average'].mean()
m = movies['vote_count'].quantile(0.90)
movies['weighted_score'] = movies.apply(lambda x: (x['vote_count']/(x['vote_count']+m)*x['vote_average']) + (m/(x['vote_count']+m)*C), axis=1)
movies['normalized_weighted'] = movies['weighted_score'] / 10

new_df = movies[['movie_id','title','vote_average','vote_count','weighted_score','normalized_weighted','release_date','tags']].copy()

# Stemming
ps = PorterStemmer()
new_df['tags_stemmed'] = new_df['tags'].apply(lambda x: ' '.join([ps.stem(w) for w in x.split()]))

os.makedirs('./artifacts', exist_ok=True)

# TF-IDF
print("Building TF-IDF...")
tfidf = TfidfVectorizer(max_features=10000, stop_words='english')
tfidf_dense = tfidf.fit_transform(new_df['tags_stemmed']).toarray().astype('float32')
faiss.normalize_L2(tfidf_dense)
tfidf_index = faiss.IndexFlatIP(tfidf_dense.shape[1])
tfidf_index.add(tfidf_dense)

# Semantic
print("Building semantic embeddings (3-5 mins)...")
sem_model = SentenceTransformer('all-MiniLM-L6-v2')
semantic_embeddings = sem_model.encode(new_df['tags'].tolist(), show_progress_bar=True).astype('float32')
faiss.normalize_L2(semantic_embeddings)
semantic_index = faiss.IndexFlatIP(semantic_embeddings.shape[1])
semantic_index.add(semantic_embeddings)

# Save everything
new_df.to_pickle('./artifacts/movies.pkl')
np.save('./artifacts/tfidf_embeddings.npy', tfidf_dense)
np.save('./artifacts/semantic_embeddings.npy', semantic_embeddings)
faiss.write_index(tfidf_index, './artifacts/tfidf_index.faiss')
faiss.write_index(semantic_index, './artifacts/semantic_index.faiss')
with open('./artifacts/tfidf_vectorizer.pkl', 'wb') as f:
    pickle.dump(tfidf, f)
with open('./artifacts/metadata.pkl', 'wb') as f:
    pickle.dump({'C': C, 'm': m, 'num_movies': len(new_df)}, f)

print("All done. Run: streamlit run app.py")