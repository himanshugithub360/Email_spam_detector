from spam_utils import VECTORIZER_PATH, load_pickle

tfidf = load_pickle(VECTORIZER_PATH)

print(type(tfidf))
print(hasattr(tfidf, "vocabulary_") or hasattr(tfidf, "transformer_list"))
