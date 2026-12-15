import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.neighbors import NearestNeighbors


# Real-world structured dataset for Matric, FSc, and University students
ACADEMIC_CATALOG = {
    "Matric": [
        {
            "id": "mat_ics",
            "title": "ICS (Intermediate in Computer Science)",
            "subtitle": "Math + Physics + Computer Science",
            "difficulty": "Intermediate Stream",
            "duration": "2 Years (11th & 12th)",
            "weights": {"Mathematics": 0.90, "Physics": 0.80, "Computer": 0.95, "Chemistry": 0.40, "Biology": 0.0},
            "tags": "coding programming software computer science artificial intelligence web development problem solving logic",
            "subjects_to_opt": ["Mathematics", "Physics", "Computer Science", "English", "Urdu"],
            "description": "Ideal for students with strong Math and Computer aptitude aiming for BS CS, Software Engineering, or AI.",
        },
        {
            "id": "mat_pre_eng",
            "title": "FSc Pre-Engineering",
            "subtitle": "Math + Physics + Chemistry",
            "difficulty": "Challenging Stream",
            "duration": "2 Years (11th & 12th)",
            "weights": {"Mathematics": 0.95, "Physics": 0.90, "Chemistry": 0.85, "Computer": 0.50, "Biology": 0.0},
            "tags": "engineering mechanics robotics electrical civil chemical physics mathematics problem solving hardware",
            "subjects_to_opt": ["Mathematics", "Physics", "Chemistry", "English", "Urdu"],
            "description": "Best suited for high scorers in Mathematics, Physics, and Chemistry targeting UET/NUST engineering programs.",
        },
        {
            "id": "mat_pre_med",
            "title": "FSc Pre-Medical",
            "subtitle": "Biology + Physics + Chemistry",
            "difficulty": "Challenging Stream",
            "duration": "2 Years (11th & 12th)",
            "weights": {"Mathematics": 0.50, "Physics": 0.80, "Chemistry": 0.90, "Computer": 0.0, "Biology": 0.95},
            "tags": "medicine doctor biology healthcare pharmacy biotechnology genetics anatomy chemistry",
            "subjects_to_opt": ["Biology", "Physics", "Chemistry", "English", "Urdu"],
            "description": "Designed for students excelling in Biology and Chemistry aiming for MBBS, BDS, Pharm-D, or Biotechnology.",
        },
        {
            "id": "mat_icom",
            "title": "I.Com / ICS (Statistics & Economics)",
            "subtitle": "Accounting + Economics + Business Math",
            "difficulty": "Moderate Stream",
            "duration": "2 Years (11th & 12th)",
            "weights": {"Mathematics": 0.70, "Physics": 0.40, "Chemistry": 0.30, "Computer": 0.65, "Biology": 0.20},
            "tags": "business finance accounting economics management entrepreneurship commerce banking statistics",
            "subjects_to_opt": ["Principles of Accounting", "Economics", "Business Math", "Statistics"],
            "description": "Strong pathway for students interested in Finance, BBA, Chartered Accountancy (CA), or Business Analytics.",
        },
    ],
    "FSc": [
        {
            "id": "fsc_cs",
            "title": "BS Computer Science / Software Engineering",
            "subtitle": "Computing & Software Systems Track",
            "difficulty": "High Demand · 4-Year Degree",
            "duration": "8 Semesters (4 Years)",
            "weights": {"Mathematics": 0.90, "Physics": 0.75, "Elective": 0.95},
            "tags": "coding software engineering web development apps algorithms computer science databases ai",
            "subjects_to_opt": ["Programming Fundamentals", "OOP", "Data Structures", "Discrete Math", "Database Systems"],
            "description": "Tailored for strong Math and Computer/Analytical scorers looking to build scalable software and AI applications.",
        },
        {
            "id": "fsc_ds",
            "title": "BS Data Science & Artificial Intelligence",
            "subtitle": "Machine Learning & Analytics Track",
            "difficulty": "Specialized · 4-Year Degree",
            "duration": "8 Semesters (4 Years)",
            "weights": {"Mathematics": 0.95, "Physics": 0.75, "Elective": 0.90},
            "tags": "artificial intelligence machine learning data science statistics python analytics neural networks",
            "subjects_to_opt": ["Linear Algebra", "Probability & Statistics", "Python for Data Science", "Machine Learning"],
            "description": "Combines statistical modeling, linear algebra, and machine learning to solve data-driven problems.",
        },
        {
            "id": "fsc_eng",
            "title": "BSc Electrical / Mechanical Engineering",
            "subtitle": "Core Engineering & Hardware Track",
            "difficulty": "Rigorous · 4-Year Degree",
            "duration": "8 Semesters (4 Years)",
            "weights": {"Mathematics": 0.92, "Physics": 0.95, "Elective": 0.85},
            "tags": "mechanics electrical circuits robotics automation thermodynamics hardware physics engineering",
            "subjects_to_opt": ["Calculus & Analytical Geometry", "Applied Physics", "Circuit Analysis", "Engineering Mechanics"],
            "description": "Aligned with strong Physics and Calculus scores for careers in energy, robotics, and manufacturing.",
        },
        {
            "id": "fsc_med",
            "title": "MBBS / Pharm-D / BS Biotechnology",
            "subtitle": "Medical & Life Sciences Track",
            "difficulty": "Competitive · 4–5 Year Degree",
            "duration": "8–10 Semesters",
            "weights": {"Mathematics": 0.45, "Physics": 0.80, "Elective": 0.95},
            "tags": "medicine healthcare biology pharmacy clinical research genetics biotechnology doctor",
            "subjects_to_opt": ["Human Anatomy", "Biochemistry", "Pharmacology", "Molecular Biology"],
            "description": "Best fit for high Biology/Chemistry scorers pursuing clinical practice or pharmaceutical research.",
        },
    ],
    "University": [
        {
            "id": "uni_ai",
            "title": "Elective Track: Applied Machine Learning & Deep Learning",
            "subtitle": "AI Specialization Electives",
            "difficulty": "Advanced Electives",
            "duration": "Next 2 Semesters",
            "weights": {"Programming": 0.88, "DSA": 0.85, "Math": 0.92, "Database": 0.75},
            "tags": "artificial intelligence machine learning deep learning nlp computer vision python data science",
            "subjects_to_opt": ["Machine Learning", "Natural Language Processing", "Neural Networks & Deep Learning"],
            "description": "Recommended based on strong Programming and Calculus/Linear Algebra fundamentals.",
        },
        {
            "id": "uni_fullstack",
            "title": "Elective Track: Full-Stack Web & Cloud Engineering",
            "subtitle": "Software Architecture Electives",
            "difficulty": "Intermediate–Advanced",
            "duration": "Next 2 Semesters",
            "weights": {"Programming": 0.92, "DSA": 0.82, "Math": 0.65, "Database": 0.90},
            "tags": "web development backend frontend django react cloud computing apis software engineering",
            "subjects_to_opt": ["Web Engineering", "Cloud Computing & DevOps", "Distributed Database Systems"],
            "description": "Ideal if you scored high in OOP and Database Systems and enjoy building end-to-end web products.",
        },
        {
            "id": "uni_data_eng",
            "title": "Elective Track: Big Data & Business Intelligence",
            "subtitle": "Data Engineering Electives",
            "difficulty": "Intermediate Electives",
            "duration": "Next 2 Semesters",
            "weights": {"Programming": 0.80, "DSA": 0.75, "Math": 0.78, "Database": 0.95},
            "tags": "sql databases big data warehousing analytics pipelines business intelligence etl",
            "subjects_to_opt": ["Data Warehousing & Mining", "Big Data Analytics", "NoSQL & Distributed Storage"],
            "description": "Leverages strong Database Systems and SQL scores to prepare you for Data Engineer roles.",
        },
    ],
}


def analyze_student_profile(education_level: str, subject_scores: dict, interests_text: str) -> dict:
    """
    Uses Scikit-Learn (TfidfVectorizer + Cosine Similarity + KNN) to evaluate
    student subject marks and interests, returning ranked recommendations,
    subject strengths, and skill gaps.
    """
    level = education_level if education_level in ACADEMIC_CATALOG else "FSc"
    candidates = ACADEMIC_CATALOG[level]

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

    # 2. Build numerical score vectors (normalized 0.0 to 1.0)
    score_keys = list(candidates[0]["weights"].keys())
    user_num_vec = np.array([[float(subject_scores.get(k, 0)) / 100.0 for k in score_keys]])
    item_num_matrix = np.array([[item["weights"].get(k, 0.0) for k in score_keys] for item in candidates])

    # Handle all-zero edge case safely
    if np.linalg.norm(user_num_vec) == 0:
        num_similarities = np.full(len(candidates), 0.5)
    else:
        num_similarities = cosine_similarity(user_num_vec, item_num_matrix).flatten()

    # 3. Build TF-IDF vectors for student interests vs pathway tags
    clean_interests = (interests_text or "").strip()
    corpus = [item["tags"] for item in candidates] + [clean_interests if clean_interests else "general"]
    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf_matrix = vectorizer.fit_transform(corpus)

    user_tfidf = tfidf_matrix[-1]
    items_tfidf = tfidf_matrix[:-1]
    text_similarities = cosine_similarity(user_tfidf, items_tfidf).flatten()

    # 4. Fit KNN (Cosine metric) on combined feature representations
    knn = NearestNeighbors(n_neighbors=len(candidates), metric="cosine")
    knn.fit(item_num_matrix)
    _, knn_indices = knn.kneighbors(user_num_vec if np.linalg.norm(user_num_vec) > 0 else item_num_matrix[:1])
    knn_rank_bonus = {idx: (len(candidates) - rank) * 0.015 for rank, idx in enumerate(knn_indices[0])}

    # 5. Compute hybrid match scores (65% Marks + 35% Interests + KNN rank boost)
    recommendations = []
    for idx, item in enumerate(candidates):
        hybrid_score = (0.65 * num_similarities[idx]) + (0.35 * text_similarities[idx]) + knn_rank_bonus.get(idx, 0)
        match_pct = min(99, max(55, int(round(hybrid_score * 100))))

        recommendations.append({
            "step": idx + 1,
            "id": item["id"],
            "title": item["title"],
            "subtitle": item["subtitle"],
            "difficulty": item["difficulty"],
            "duration": item["duration"],
            "match_score": match_pct,
            "subjects_to_opt": item["subjects_to_opt"],
            "description": item["description"],
        })

    # Sort highest match first and re-assign step numbers
    recommendations.sort(key=lambda x: x["match_score"], reverse=True)
    for i, rec in enumerate(recommendations, start=1):
        rec["step"] = i
        rec["status"] = "Top Recommendation" if i == 1 else f"Alternative #{i}"

    # Overall readiness score based on average non-zero marks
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