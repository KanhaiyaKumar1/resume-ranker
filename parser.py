"""
parser.py
---------
Extracts structured information from raw resume text.
No external AI/API used — pure regex + keyword matching.
"""

import re
from io import BytesIO

#  optional readers 
try:
    import pdfplumber
    PDF_OK = True
except ImportError:
    PDF_OK = False

try:
    from docx import Document as DocxDocument
    DOCX_OK = True
except ImportError:
    DOCX_OK = False



#  Master skill list  (add more as needed)

SKILL_LIST = [
    # Languages
    "python", "java", "javascript", "typescript", "c++", "c#", "c",
    "ruby", "go", "golang", "rust", "kotlin", "swift", "php", "scala",
    "r", "matlab", "perl", "bash", "shell",
    # Web frameworks
    "django", "flask", "fastapi", "spring", "springboot", "express",
    "react", "angular", "vue", "next.js", "nuxt", "svelte",
    "node.js", "nodejs", "asp.net", "laravel", "rails",
    # Data / ML
    "machine learning", "deep learning", "nlp", "natural language processing",
    "computer vision", "tensorflow", "pytorch", "keras", "scikit-learn",
    "pandas", "numpy", "scipy", "matplotlib", "seaborn", "plotly",
    "data analysis", "data science", "statistics", "spark", "hadoop",
    "tableau", "power bi", "excel",
    # Cloud / DevOps
    "aws", "azure", "gcp", "google cloud", "docker", "kubernetes",
    "ci/cd", "jenkins", "github actions", "terraform", "ansible",
    "linux", "git", "bitbucket",
    # Databases
    "sql", "mysql", "postgresql", "postgres", "mongodb", "redis",
    "elasticsearch", "sqlite", "oracle", "cassandra", "dynamodb",
    "firebase",
    # APIs / Architecture
    "rest api", "rest", "graphql", "microservices", "api",
    "websocket", "grpc",
    # Other
    "agile", "scrum", "jira", "testing", "unit testing", "pytest",
    "oop", "design patterns", "html", "css", "sass",
]


#  Regex patterns

EMAIL_RE    = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
PHONE_RE    = re.compile(r"(\+?[\d][\d\s\-().]{7,14}[\d])")
GITHUB_RE   = re.compile(r"github\.com/[\w\-]+", re.I)
LINKEDIN_RE = re.compile(r"linkedin\.com/in/[\w\-]+", re.I)

DEGREE_RE = re.compile(
    r"\b(b\.?tech|m\.?tech|b\.?e\.?|m\.?e\.?|b\.?sc|m\.?sc|phd|ph\.d|"
    r"mba|bachelor|master|doctorate|diploma|b\.?c\.?a|m\.?c\.?a|"
    r"b\.?com|m\.?com|12th|10th|hsc|ssc)\b",
    re.I,
)

EXP_PATTERNS = [
    re.compile(r"(\d+\.?\d*)\s*\+?\s*years?\s+of\s+(?:work\s+)?experience", re.I),
    re.compile(r"(\d+\.?\d*)\s*\+?\s*yrs?\s+(?:of\s+)?experience", re.I),
    re.compile(r"experience[:\s\-]+(\d+\.?\d*)\s*\+?\s*years?", re.I),
    re.compile(r"(\d+\.?\d*)\s*\+?\s*years?\s+(?:in|of)\s+\w+", re.I),
]

CITY_HINTS = [
    "delhi", "mumbai", "bangalore", "bengaluru", "hyderabad", "chennai",
    "pune", "kolkata", "noida", "gurgaon", "gurugram", "ahmedabad",
    "jaipur", "surat", "lucknow", "chandigarh", "indore", "bhopal",
    "new york", "san francisco", "london", "berlin", "toronto",
    "remote", "work from home", "wfh",
]



#  File → text

def pdf_to_text(data: bytes) -> str:
    if not PDF_OK:
        return data.decode("utf-8", errors="ignore")
    parts = []
    with pdfplumber.open(BytesIO(data)) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                parts.append(t)
    return "\n".join(parts)


def docx_to_text(data: bytes) -> str:
    if not DOCX_OK:
        return data.decode("utf-8", errors="ignore")
    doc = DocxDocument(BytesIO(data))
    return "\n".join(p.text for p in doc.paragraphs)


def file_to_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    if name.endswith(".pdf"):
        text = pdf_to_text(data)
        if not text.strip():
            text = data.decode("utf-8", errors="ignore")
        return text
    if name.endswith(".docx"):
        return docx_to_text(data)
    return data.decode("utf-8", errors="ignore")

#  Field extractors

def extract_name(text: str) -> str:
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    for line in lines[:6]:
        # skip lines that look like contact info
        if EMAIL_RE.search(line) or PHONE_RE.search(line):
            continue
        if re.search(r"(objective|summary|experience|education|skill)", line, re.I):
            continue
        words = line.split()
        if 1 < len(words) <= 5 and all(
            w[0].isupper() for w in words if w.isalpha() and len(w) > 1
        ):
            return line
    return lines[0] if lines else "Unknown"


def extract_email(text: str) -> str:
    m = EMAIL_RE.search(text)
    return m.group() if m else ""


def extract_phone(text: str) -> str:
    m = PHONE_RE.search(text)
    if m:
        digits = re.sub(r"[^\d+]", "", m.group())
        if len(digits) >= 7:
            return digits
    return ""


def extract_links(text: str) -> dict:
    gh = GITHUB_RE.search(text)
    li = LINKEDIN_RE.search(text)
    return {
        "github":   gh.group() if gh else "",
        "linkedin": li.group() if li else "",
    }


def extract_skills(text: str) -> list:
    found = []
    tl = text.lower()
    for skill in SKILL_LIST:
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, tl):
            found.append(skill)
    return found


def extract_education(text: str) -> list:
    found = list({m.group().upper() for m in DEGREE_RE.finditer(text)})
    return found


def extract_experience_years(text: str) -> float:
    # Sirf explicitly likha hua experience consider karo
    # Date ranges se calculate nahi karenge (education dates bhi hoti hain)
    for pat in EXP_PATTERNS:
        m = pat.search(text)
        if m:
            return float(m.group(1))
    return -1.0   # -1 matlab "Fresher / not mentioned"


def extract_location(text: str) -> str:
    tl = text.lower()
    for city in CITY_HINTS:
        if re.search(r"\b" + re.escape(city) + r"\b", tl):
            return city.title()
    return ""



#  Main parse function

def parse_resume(text: str) -> dict:
    links = extract_links(text)
    return {
        "name":             extract_name(text),
        "email":            extract_email(text),
        "phone":            extract_phone(text),
        "github":           links["github"],
        "linkedin":         links["linkedin"],
        "skills":           extract_skills(text),
        "education":        extract_education(text),
        "experience_years": extract_experience_years(text),
        "location":         extract_location(text),
        "raw_text":         text,
    }