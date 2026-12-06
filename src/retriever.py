"""TF-IDF retriever over all chunks; each strategy restricts the candidate set."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer


# small French stop-word list so that function words do not drive the ranking
STOP = ("a au aux avec ce ces dans de des du elle en et il la le les leur lui ne pas par pour qu que qui sa se "
        "son sur un une est sont l d s n ou quelle quel quelles").split()


class Retriever:
    def __init__(self, chunks):
        self.ids = [c["chunk_id"] for c in chunks]
        self.vec = TfidfVectorizer(lowercase=True, strip_accents="unicode", ngram_range=(1, 2), sublinear_tf=True,
                                   stop_words=STOP)
        self.X = self.vec.fit_transform([c["text"] for c in chunks])

    def search(self, query, allowed, k):
        """Top-k chunk ids among `allowed`, by cosine similarity (ties broken by corpus order)."""
        if not allowed:
            return []
        q = self.vec.transform([query])
        scores = (self.X @ q.T).toarray().ravel()
        idx = [i for i, cid in enumerate(self.ids) if cid in allowed]
        idx.sort(key=lambda i: (-scores[i], i))
        return [self.ids[i] for i in idx[:k]]
