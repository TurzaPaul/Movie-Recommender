import pandas as pd
import numpy as np
import faiss
import pickle
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer

# Load movies
movies = pd.read_pickle('./artifacts/movies.pkl')
print(f"Loaded {len(movies)} movies")

# TF-IDF
print("Building TF-IDF...")
tfidf = TfidfVectorizer(max_features=10000, stop_words='english')
tfidf_matrix = tfidf.fit_transform(movies['tags'].apply(lambda x: x))
tfidf_dense = tfidf_matrix.toarray().astype('float32')
faiss.normalize_L2(tfidf_dense)
tfidf_index = faiss.IndexFlatIP(tfidf_dense.shape[1])
tfidf_index.add(tfidf_dense)

# Semantic
print("Building semantic embeddings (3-5 mins)...")
sem_model = SentenceTransformer('all-MiniLM-L6-v2')
semantic_embeddings = sem_model.encode(movies['tags'].tolist(), show_progress_bar=True).astype('float32')
faiss.normalize_L2(semantic_embeddings)
semantic_index = faiss.IndexFlatIP(semantic_embeddings.shape[1])
semantic_index.add(semantic_embeddings)

# Save
print("Saving...")
np.save('./artifacts/tfidf_embeddings.npy', tfidf_dense)
np.save('./artifacts/semantic_embeddings.npy', semantic_embeddings)
faiss.write_index(tfidf_index, './artifacts/tfidf_index.faiss')
faiss.write_index(semantic_index, './artifacts/semantic_index.faiss')
with open('./artifacts/tfidf_vectorizer.pkl', 'wb') as f:
    pickle.dump(tfidf, f)

print("Done. Now run: streamlit run app.py")