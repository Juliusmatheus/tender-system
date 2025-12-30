import math
import re
from collections import Counter
from typing import Dict, Iterable, List, Tuple

from django.utils import timezone

from .models import Application, Tender


_WORD_RE = re.compile(r"[a-z0-9]+", re.IGNORECASE)


def _tokens(text: str) -> List[str]:
    return _WORD_RE.findall((text or "").lower())


def _cosine_similarity(a: Counter, b: Counter) -> float:
    if not a or not b:
        return 0.0
    common = set(a.keys()) & set(b.keys())
    dot = sum(a[t] * b[t] for t in common)
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return float(dot / (norm_a * norm_b))


def score_application(tender: Tender, application: Application) -> Tuple[float, Dict]:
    """
    Lightweight, explainable "AI" scoring:
    - Text similarity between tender text and cover letter (cosine on term frequencies)
    - Keyword overlap ratio
    - Cover letter length adequacy
    - Early submission bonus (earlier tends to indicate preparedness)
    """
    tender_text = f"{tender.title}\n{tender.reference_no}\n{tender.description}"
    applicant_text = application.cover_letter or ""

    t_tokens = _tokens(tender_text)
    a_tokens = _tokens(applicant_text)

    t_tf = Counter(t_tokens)
    a_tf = Counter(a_tokens)

    cosine = _cosine_similarity(t_tf, a_tf)

    t_set = set(t_tokens)
    a_set = set(a_tokens)
    overlap = (len(t_set & a_set) / max(len(t_set), 1)) if t_set else 0.0

    # length: aim for ~150-250 words; normalize to 0..1
    a_len = len(a_tokens)
    length_score = min(a_len / 200.0, 1.0)

    # early: 1.0 if submitted at creation, 0.0 if at/after deadline
    created = getattr(tender, "created_at", None) or timezone.now()
    deadline = tender.deadline_at
    total_window = max((deadline - created).total_seconds(), 1.0)
    elapsed = (application.submitted_at - created).total_seconds()
    early_score = 1.0 - min(max(elapsed / total_window, 0.0), 1.0)

    # Weighted score
    score = (0.55 * cosine) + (0.25 * overlap) + (0.10 * length_score) + (0.10 * early_score)
    score = round(float(score) * 100.0, 2)  # 0..100-ish

    common_terms = [w for w, _ in (t_tf & a_tf).most_common(8)]
    explanation = {
        "cosine_similarity": round(cosine, 4),
        "keyword_overlap": round(overlap, 4),
        "cover_letter_words": a_len,
        "early_submission": round(early_score, 4),
        "top_matching_terms": common_terms,
    }
    return score, explanation


def rank_applications(tender: Tender, applications: Iterable[Application]) -> List[Application]:
    """
    Scores + persists `ai_score`/`ai_explanation` on each application.
    Returns applications sorted by ai_score desc.
    """
    scored: List[Tuple[Application, float]] = []
    for app in applications:
        s, exp = score_application(tender, app)
        app.ai_score = s
        app.ai_explanation = exp
        app.save(update_fields=["ai_score", "ai_explanation"])
        scored.append((app, s))

    scored.sort(key=lambda x: (x[1] is None, x[1]), reverse=True)
    return [a for a, _ in scored]


def recommend_tenders_for_profile(profile_text: str, tenders: Iterable[Tender], limit: int = 8) -> List[Tuple[Tender, float, Dict]]:
    """
    Recommend tenders based on applicant profile text (business/services).
    Returns (tender, score, explanation) sorted by score desc.
    """
    p_tokens = _tokens(profile_text or "")
    p_tf = Counter(p_tokens)
    p_set = set(p_tokens)

    ranked: List[Tuple[Tender, float, Dict]] = []
    for t in tenders:
        tender_text = f"{t.title}\n{t.reference_no}\n{t.description}"
        t_tokens = _tokens(tender_text)
        t_tf = Counter(t_tokens)
        t_set = set(t_tokens)

        cosine = _cosine_similarity(p_tf, t_tf)
        overlap = (len(p_set & t_set) / max(len(p_set), 1)) if p_set else 0.0
        score = round(((0.7 * cosine) + (0.3 * overlap)) * 100.0, 2)
        common_terms = [w for w, _ in (p_tf & t_tf).most_common(6)]
        ranked.append((t, score, {"cosine_similarity": round(cosine, 4), "keyword_overlap": round(overlap, 4), "top_matching_terms": common_terms}))

    ranked.sort(key=lambda x: x[1], reverse=True)
    return ranked[:limit]


