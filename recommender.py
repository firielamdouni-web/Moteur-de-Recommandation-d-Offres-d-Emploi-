import json
import math
import os
from collections import Counter

INPUT_PATH = os.path.join("outputs", "cleaned_jobs.json")
TFIDF_PATH = os.path.join("outputs", "tfidf_index.json")
RECO_PATH = os.path.join("outputs", "recommendations.json")

TARGET_PROFILES = {
    "Profil_Data": ["python", "sql", "spark", "hadoop", "scala"],
    "Profil_NLP": ["python", "transformers", "nlp", "pytorch", "regex"],
    "Profil_Backend": ["python", "django", "api", "git", "bash"],
}


class TfidfRecommender:
    def __init__(self, jobs):
        self.jobs = jobs
        self.documents = {job["id_offre"]: job["tokens_description"] for job in jobs}
        self.document_frequencies = Counter()
        self.idf = {}
        self.document_vectors = {}

    def fit(self):
        self._build_document_frequencies()
        self._build_idf()
        self._build_document_vectors()
        return self

    def _build_document_frequencies(self):
        for tokens in self.documents.values():
            for token in set(tokens):
                self.document_frequencies[token] += 1

    def _build_idf(self):
        total_documents = len(self.documents)
        self.idf = {
            token: math.log(total_documents / frequency)
            for token, frequency in self.document_frequencies.items()
            if frequency > 0
        }

    def _tf_weight(self, count):
        return math.log1p(count)

    def _vectorize_tokens(self, tokens):
        counts = Counter(tokens)
        return {
            token: self._tf_weight(count) * self.idf.get(token, 0.0)
            for token, count in counts.items()
            if token in self.idf
        }

    def _build_document_vectors(self):
        for doc_id, tokens in self.documents.items():
            self.document_vectors[doc_id] = self._vectorize_tokens(tokens)

    @staticmethod
    def cosine_similarity(vector_a, vector_b):
        common_tokens = set(vector_a) & set(vector_b)
        if not common_tokens:
            return 0.0

        dot_product = sum(vector_a[token] * vector_b[token] for token in common_tokens)
        norm_a = math.sqrt(sum(weight * weight for weight in vector_a.values()))
        norm_b = math.sqrt(sum(weight * weight for weight in vector_b.values()))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot_product / (norm_a * norm_b)

    def build_profile_vector(self, skills):
        return {skill: self.idf.get(skill, 0.0) for skill in skills}

    def rank_jobs_for_profile(self, skills, top_n=3):
        profile_vector = self.build_profile_vector(skills)
        scores = []

        for doc_id, doc_vector in self.document_vectors.items():
            score = self.cosine_similarity(profile_vector, doc_vector)
            scores.append(
                {
                    "id_offre": doc_id,
                    "score": round(score, 4),
                }
            )

        scores.sort(key=lambda item: (-item["score"], item["id_offre"]))
        return scores[:top_n]

    def export_tfidf_index(self):
        tfidf_index = {}
        for doc_id, tokens in self.documents.items():
            counts = Counter(tokens)
            for token, count in counts.items():
                weight = self._tf_weight(count) * self.idf.get(token, 0.0)
                tfidf_index.setdefault(token, {})[doc_id] = round(weight, 6)
        return tfidf_index


def main():
    with open(INPUT_PATH, encoding="utf-8") as f:
        cleaned_jobs = json.load(f)

    recommender = TfidfRecommender(cleaned_jobs).fit()

    tfidf_index = recommender.export_tfidf_index()
    os.makedirs("outputs", exist_ok=True)

    with open(TFIDF_PATH, "w", encoding="utf-8") as f:
        json.dump(tfidf_index, f, ensure_ascii=False, indent=2)

    recommendations = {}
    for profile_name, skills in TARGET_PROFILES.items():
        recommendations[profile_name] = recommender.rank_jobs_for_profile(skills, top_n=3)

    with open(RECO_PATH, "w", encoding="utf-8") as f:
        json.dump(recommendations, f, ensure_ascii=False, indent=2)

    print(f"Index TF-IDF écrit dans {TFIDF_PATH}")
    print(f"Recommandations écrites dans {RECO_PATH}")

    for profile_name, results in recommendations.items():
        print(f"\n{profile_name}")
        for item in results:
            print(f"  {item['id_offre']} -> {item['score']}")


if __name__ == "__main__":
    main()