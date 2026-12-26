import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.neighbors import NearestNeighbors
from .models import Pathway


def analyze_student_profile(education_level: str, subject_scores: dict, interests_text: str) -> dict:
    level = education_level if education_level in ('Matric', 'FSc', 'University') else 'FSc'

    # Query real pathways from Supabase PostgreSQL
    db_pathways = list(Pathway.objects.filter(education_level=level))
    if not db_pathways:
        return {
            "education_level": level,
            "top_recommendation": None,
            "recommendations": [],
            "strengths": [],
            "gaps": ["No pathways found in database. Run: python manage.py seed_pathways"],
            "readiness_score": 0,
        }

    # 1. Identify subject strengths (>= 80) and gaps (< 70)
    strengths = []
    gaps = []
    for subj, raw_val in subject_scores.items():
        try:
            score = float(raw_val)
        except (ValueError, TypeError):
            score = 0.0
        if score >= 80:
            strengths.append(f"{subj} ({int(score)}%)")
        elif 0 < score < 70:
            gaps.append(f"{subj} ({int(score)}% — Needs Foundation)")

    if not strengths and subject_scores:
        best_subj = max(subject_scores.items(), key=lambda x: float(x[1] or 0))
        strengths.append(f"{best_subj[0]} ({int(float(best_subj[1] or 0))}%)")

    # 2. Build numerical score vectors from DB weights
    score_keys = list(db_pathways[0].weights.keys())
    user_num_vec = np.array([[float(subject_scores.get(k, 0)) / 100.0 for k in score_keys]])
    item_num_matrix = np.array([[p.weights.get(k, 0.0) for k in score_keys] for p in db_pathways])

    if np.linalg.norm(user_num_vec) == 0:
        num_similarities = np.full(len(db_pathways), 0.5)
    else:
        num_similarities = cosine_similarity(user_num_vec, item_num_matrix).flatten()

    # 3. TF-IDF text similarity on DB tags
    clean_interests = (interests_text or "").strip()
    corpus = [p.tags for p in db_pathways] + [clean_interests if clean_interests else "general"]
    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf_matrix = vectorizer.fit_transform(corpus)
    text_similarities = cosine_similarity(tfidf_matrix[-1], tfidf_matrix[:-1]).flatten()

    # 4. KNN ranking
    knn = NearestNeighbors(n_neighbors=len(db_pathways), metric="cosine")
    knn.fit(item_num_matrix)
    _, knn_indices = knn.kneighbors(user_num_vec if np.linalg.norm(user_num_vec) > 0 else item_num_matrix[:1])
    knn_rank_bonus = {idx: (len(db_pathways) - rank) * 0.015 for rank, idx in enumerate(knn_indices[0])}

    # 5. Combine hybrid score (65% Marks + 35% Interests + KNN bonus)
    recommendations = []
    for idx, p in enumerate(db_pathways):
        hybrid_score = (0.65 * num_similarities[idx]) + (0.35 * text_similarities[idx]) + knn_rank_bonus.get(idx, 0)
        match_pct = min(99, max(55, int(round(hybrid_score * 100))))

        recommendations.append({
            "step": idx + 1,
            "id": p.code,
            "db_id": p.id,
            "title": p.title,
            "subtitle": p.subtitle,
            "difficulty": p.difficulty,
            "duration": p.duration,
            "match_score": match_pct,
            "subjects_to_opt": p.subjects_to_opt,
            "description": p.description,
        })

    recommendations.sort(key=lambda x: x["match_score"], reverse=True)
    for i, rec in enumerate(recommendations, start=1):
        rec["step"] = i
        rec["status"] = "Top Recommendation" if i == 1 else f"Alternative #{i}"

    valid_scores = [float(v) for v in subject_scores.values() if float(v or 0) > 0]
    readiness_score = int(round(sum(valid_scores) / len(valid_scores))) if valid_scores else 72

    return {
        "education_level": level,
        "top_recommendation": recommendations[0] if recommendations else None,
        "recommendations": recommendations,
        "strengths": strengths,
        "gaps": gaps if gaps else ["No critical subject gaps detected"],
        "readiness_score": readiness_score,
    }