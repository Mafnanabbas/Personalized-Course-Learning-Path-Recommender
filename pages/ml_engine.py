import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.neighbors import NearestNeighbors
from .models import Pathway

SUBJECT_ALIASES = {
    "math": ["math", "calculus", "algebra", "stats", "statistics", "discrete", "geometry"],
    "physics": ["physics", "mechanics", "circuit", "electronics", "thermo", "waves"],
    "chemistry": ["chem", "chemistry", "organic", "inorganic", "biochem"],
    "biology": ["bio", "biology", "anatomy", "physiology", "genetics", "medicine", "pharma"],
    "programming": ["prog", "programming", "python", "oop", "c++", "java", "coding", "web", "software", "computer"],
    "dsa": ["dsa", "data structure", "algorithm"],
    "database": ["db", "database", "sql", "warehouse"],
    "computer": ["computer", "cs", "ict", "it"],
}

# Maps a University student's CURRENT degree directly to relevant domain tags
DEGREE_DOMAIN_EXPANSION = {
    "computer engineering": "computer science programming software embedded robotics artificial intelligence machine learning cybersecurity web hardware algorithms",
    "software engineering": "software engineering web development backend frontend coding programming apis cloud databases",
    "computer science": "computer science programming algorithms data science artificial intelligence machine learning software cybersecurity",
    "data science": "data science artificial intelligence machine learning python statistics analytics big data",
    "artificial intelligence": "artificial intelligence machine learning deep learning neural networks nlp data science python",
    "electrical engineering": "electrical power grid circuits electronics renewable energy robotics control systems",
    "mechanical engineering": "mechanical robotics cad thermodynamics automation manufacturing mechatronics",
    "civil engineering": "civil structural concrete steel bridges geotechnical hydrology construction",
    "chemical engineering": "chemical process petroleum polymers environmental sustainability",
    "mbbs": "medicine clinical mbbs doctor surgery pathology anatomy physiology healthcare",
    "pharmacy": "pharmacy pharmacology biotechnology genetics drug discovery biochemistry",
    "bba": "business finance accounting economics management marketing fintech banking",
}


def _normalize_scores(raw_scores: dict) -> dict:
    buckets = {}
    for raw_name, raw_val in (raw_scores or {}).items():
        try:
            score = float(raw_val)
        except (ValueError, TypeError):
            continue
        if score <= 0:
            continue
        low = raw_name.lower()
        matched = False
        for canon, keywords in SUBJECT_ALIASES.items():
            if any(k in low for k in keywords):
                buckets.setdefault(canon, []).append(score)
                matched = True
        if not matched:
            buckets.setdefault(low, []).append(score)
    return {k: round(sum(v) / len(v), 1) for k, v in buckets.items()}


def _expand_interests(interests_text: str) -> str:
    low = (interests_text or "").lower()
    expanded = [interests_text or ""]
    for deg, tags in DEGREE_DOMAIN_EXPANSION.items():
        if deg in low:
            expanded.append(tags)
    return " ".join(expanded).strip() or "general"


def analyze_student_profile(education_level: str, subject_scores: dict, interests_text: str) -> dict:
    level = education_level if education_level in ("Matric", "FSc", "University") else "FSc"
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

    norm_scores = _normalize_scores(subject_scores)
    expanded_interests = _expand_interests(interests_text)

    # 1. Identify subject strengths (>= 80) and gaps (< 70)
    strengths, gaps = [], []
    for subj, raw_val in (subject_scores or {}).items():
        try:
            score = float(raw_val)
        except (ValueError, TypeError):
            continue
        if score >= 80:
            strengths.append(f"{subj} ({int(score)}%)")
        elif 0 < score < 70:
            gaps.append(f"{subj} ({int(score)}% — Needs Foundation)")

    if not strengths and subject_scores:
        best_subj = max(subject_scores.items(), key=lambda x: float(x[1] or 0))
        strengths.append(f"{best_subj[0]} ({int(float(best_subj[1] or 0))}%)")

    # 2. Numerical vector similarity (for University, exclude Matric Bio/Chem unless degree is Bio/Chem)
    all_keys = sorted({k for p in db_pathways for k in (p.weights or {}).keys()})
    low_int = expanded_interests.lower()
    if level == "University" and not any(w in low_int for w in ["bio", "med", "mbbs", "pharm", "chem"]):
        norm_scores["biology"] = 0.0
        norm_scores["chemistry"] = 0.0

    user_vec = np.array([[norm_scores.get(k.lower(), 0.0) / 100.0 for k in all_keys]])
    item_matrix = np.array([[(p.weights or {}).get(k, 0.0) for k in all_keys] for p in db_pathways])

    if np.linalg.norm(user_vec) == 0:
        num_sims = np.full(len(db_pathways), 0.5)
    else:
        num_sims = cosine_similarity(user_vec, item_matrix).flatten()

    # 3. TF-IDF with bigrams (1,2) so "computer engineering" beats generic "engineering"
    corpus = [p.tags for p in db_pathways] + [expanded_interests]
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    tfidf_matrix = vectorizer.fit_transform(corpus)
    text_sims = cosine_similarity(tfidf_matrix[-1], tfidf_matrix[:-1]).flatten()

    # 4. KNN ranking
    knn = NearestNeighbors(n_neighbors=len(db_pathways), metric="cosine")
    knn.fit(item_matrix)
    _, knn_indices = knn.kneighbors(user_vec if np.linalg.norm(user_vec) > 0 else item_matrix[:1])
    knn_bonus = {idx: (len(db_pathways) - rank) * 0.012 for rank, idx in enumerate(knn_indices[0])}

    # 5. Hybrid score: University prioritizes current degree/domain (70%) + relevant scores (30%)
    recommendations = []
    for idx, p in enumerate(db_pathways):
        if level == "University":
            hybrid = (0.30 * num_sims[idx]) + (0.70 * text_sims[idx]) + knn_bonus.get(idx, 0)
        else:
            hybrid = (0.65 * num_sims[idx]) + (0.35 * text_sims[idx]) + knn_bonus.get(idx, 0)

        match_pct = min(98, max(42, int(round((hybrid * 115) + 12))))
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

    valid_scores = [float(v) for v in (subject_scores or {}).values() if v and float(v) > 0]
    readiness_score = int(round(sum(valid_scores) / len(valid_scores))) if valid_scores else 72

    return {
        "education_level": level,
        "top_recommendation": recommendations[0] if recommendations else None,
        "recommendations": recommendations,
        "strengths": strengths,
        "gaps": gaps if gaps else ["No critical subject gaps detected"],
        "readiness_score": readiness_score,
    }