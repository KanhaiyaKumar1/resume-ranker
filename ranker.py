"""
ranker.py
---------
Scoring & ranking engine.

Weights (as per assignment):
  Skills Match  : 50%
  Experience    : 25%
  Education     : 10%
  Location      : 15%
"""

import re
import math
from collections import Counter

from parser import SKILL_LIST, extract_skills, extract_location


#  TF-IDF helpers  (used as a bonus signal inside skill scoring)

STOPWORDS = {
    "a","an","the","and","or","but","in","on","at","to","for","of","with",
    "by","from","is","are","was","were","be","been","have","has","had",
    "do","does","did","will","would","could","should","may","might","shall",
    "can","i","we","you","he","she","they","it","this","that","these","those",
    "my","your","our","their","its","as","if","not","no","so","up","also",
    "about","into","than","then","there","here","when","which","who","what",
    "how","why","all","any","each","both","few","more","most","other","some",
    "such","only","own","same","too","very","just","over","after","before",
    "during","between","through","per","etc","vs",
}

def _tokenize(text: str) -> list:
    text = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    return [t for t in text.split() if t not in STOPWORDS and len(t) > 1]

def _tf(tokens: list) -> dict:
    c = Counter(tokens)
    n = len(tokens) or 1
    return {w: v/n for w, v in c.items()}

def _cosine(a: dict, b: dict) -> float:
    common = set(a) & set(b)
    if not common:
        return 0.0
    dot  = sum(a[w] * b[w] for w in common)
    magA = math.sqrt(sum(v**2 for v in a.values()))
    magB = math.sqrt(sum(v**2 for v in b.values()))
    if not magA or not magB:
        return 0.0
    return dot / (magA * magB)



#  JD analysis

DEGREE_IMPORTANCE = {
    "phd": 4, "ph.d": 4,
    "m.tech": 3, "mtech": 3, "m.e": 3, "msc": 3, "m.sc": 3, "mca": 3, "mba": 3,
    "b.tech": 2, "btech": 2, "b.e": 2, "bsc": 2, "b.sc": 2, "bca": 2,
    "diploma": 1, "12th": 0, "10th": 0, "hsc": 0, "ssc": 0,
}

JD_EXP_RE = re.compile(r"(\d+)\s*\+?\s*years?", re.I)

LOCATION_ALIASES = {
    "bangalore": ["bengaluru", "bangalore"],
    "bengaluru": ["bengaluru", "bangalore"],
    "remote":    ["remote", "work from home", "wfh"],
}


def extract_jd_skills(jd: str) -> list:
    return extract_skills(jd)


def extract_jd_experience(jd: str) -> float:
    m = JD_EXP_RE.search(jd)
    return float(m.group(1)) if m else 0.0


def extract_jd_location(jd: str) -> str:
    return extract_location(jd)


def extract_jd_education(jd: str) -> str:
    """Return the minimum degree the JD asks for, or empty."""
    jd_l = jd.lower()
    for deg in ("phd", "m.tech", "mtech", "msc", "mba", "b.tech", "btech", "bsc", "diploma"):
        if deg in jd_l:
            return deg
    return ""



#  Individual scoring functions  (each returns 0.0–1.0)

def score_skills(resume_skills: list, jd_skills: list, resume_text: str, jd_text: str) -> float:
    """
    Two-part score:
      70% → hard skill overlap (keyword match)
      30% → TF-IDF cosine similarity (catches paraphrased skills)
    """
    # Hard overlap
    if jd_skills:
        matched = set(s.lower() for s in resume_skills) & set(s.lower() for s in jd_skills)
        hard = len(matched) / len(jd_skills)
    else:
        hard = 0.0

    # TF-IDF cosine
    jd_tf  = _tf(_tokenize(jd_text))
    res_tf = _tf(_tokenize(resume_text))
    soft   = _cosine(jd_tf, res_tf)

    return min(1.0, hard * 0.70 + soft * 0.30)


def score_experience(resume_years: float, required_years: float) -> float:
    # -1 matlab Fresher (explicitly nahi likha resume mein)
    if resume_years < 0:
        return 0.5 if required_years <= 0 else 0.2
    if required_years <= 0:
        return min(resume_years / 5.0, 1.0)
    if resume_years >= required_years:
        return 1.0
    return resume_years / required_years


def score_education(resume_edu: list, jd_edu: str) -> float:
    if not resume_edu:
        return 0.0

    # find best degree in resume
    best = 0
    for deg in resume_edu:
        key = deg.lower().replace(".", "").replace(" ", "")
        for k, v in DEGREE_IMPORTANCE.items():
            kn = k.replace(".", "").replace(" ", "")
            if kn in key or key in kn:
                best = max(best, v)
                break

    if not jd_edu:
        # no specific requirement — reward having any degree
        return min(best / 2.0, 1.0)

    req_key = jd_edu.replace(".", "").replace(" ", "")
    req_val = 0
    for k, v in DEGREE_IMPORTANCE.items():
        kn = k.replace(".", "").replace(" ", "")
        if kn in req_key or req_key in kn:
            req_val = v
            break

    if req_val == 0:
        return 1.0 if best > 0 else 0.0
    return min(best / req_val, 1.0)


def score_location(resume_loc: str, jd_loc: str) -> float:
    if not jd_loc:
        return 1.0   # no preference stated → full marks
    if not resume_loc:
        return 0.3   # location unknown → partial

    rl = resume_loc.lower()
    jl = jd_loc.lower()

    # exact or alias match
    aliases = LOCATION_ALIASES.get(jl, [jl])
    if any(a in rl for a in aliases):
        return 1.0

    # remote is always acceptable
    if "remote" in rl or "remote" in jl:
        return 0.9

    return 0.2   # different city



#  Main ranking function

WEIGHTS = {
    "skills":     0.50,
    "experience": 0.25,
    "education":  0.10,
    "location":   0.15,
}

def rank_resumes(jd_text: str, resumes: list) -> list:
    """
    Parameters
    ----------
    jd_text : str
    resumes : list of dicts from parser.parse_resume()

    Returns
    -------
    Sorted list of dicts with score breakdown added.
    """
    jd_skills  = extract_jd_skills(jd_text)
    jd_years   = extract_jd_experience(jd_text)
    jd_edu     = extract_jd_education(jd_text)
    jd_loc     = extract_jd_location(jd_text)

    results = []

    for r in resumes:
        raw = r.get("raw_text", "")

        s_skill = score_skills(r["skills"], jd_skills, raw, jd_text)
        s_exp   = score_experience(r["experience_years"], jd_years)
        s_edu   = score_education(r["education"], jd_edu)
        s_loc   = score_location(r["location"], jd_loc)

        final = (
            s_skill * WEIGHTS["skills"] +
            s_exp   * WEIGHTS["experience"] +
            s_edu   * WEIGHTS["education"] +
            s_loc   * WEIGHTS["location"]
        )

        matched  = list(set(s.lower() for s in r["skills"]) & set(s.lower() for s in jd_skills))
        missing  = list(set(s.lower() for s in jd_skills)  - set(s.lower() for s in r["skills"]))

        results.append({
            **r,
            # scores (0–100)
            "skill_score":  round(s_skill * 100, 1),
            "exp_score":    round(s_exp   * 100, 1),
            "edu_score":    round(s_edu   * 100, 1),
            "loc_score":    round(s_loc   * 100, 1),
            "final_score":  round(final   * 100, 1),
            # extra info
            "matched_skills": matched,
            "missing_skills": missing,
            "jd_skills":      jd_skills,
            "jd_years":       jd_years,
            "jd_location":    jd_loc,
        })

    results.sort(key=lambda x: x["final_score"], reverse=True)
    for i, r in enumerate(results):
        r["rank"] = i + 1

    return results