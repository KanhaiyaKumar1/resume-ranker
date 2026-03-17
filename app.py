"""
app.py  —  Streamlit UI for ResumeRank
---------------------------------------
Talks to FastAPI backend at http://localhost:8000
Run:  streamlit run app.py
"""

import streamlit as st
import requests
import pandas as pd

API_URL = "http://localhost:8000"

#  Page config

st.set_page_config(
    page_title="ResumeRank — AI Resume Ranking",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

#  Custom CSS

st.markdown("""
<style>
  /* General */
  [data-testid="stAppViewContainer"] { background: #0e1117; }
  [data-testid="stSidebar"]          { background: #151820; border-right: 1px solid #232735; }

  h1, h2, h3 { font-family: 'Segoe UI', sans-serif; }

  /* Rank card */
  .rank-card {
    background: #151820;
    border: 1px solid #232735;
    border-radius: 12px;
    padding: 20px 24px;
    margin-bottom: 14px;
  }
  .rank-card.top1 { border-color: #6c63ff; }
  .rank-card.top2 { border-color: #3a3760; }
  .rank-card.top3 { border-color: #2e2d44; }

  .rank-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 14px;
  }
  .rank-num {
    font-size: 1.6rem;
    font-weight: 800;
    color: #6c63ff;
  }
  .cand-name {
    font-size: 1.1rem;
    font-weight: 700;
    color: #e8eaf2;
  }
  .cand-file {
    font-size: 0.75rem;
    color: #6b7280;
    font-family: monospace;
  }
  .big-score {
    font-size: 2rem;
    font-weight: 800;
    text-align: right;
  }

  /* Skill tags */
  .tag-match   { background:#0d2b1d; color:#43e97b; border:1px solid #1a5c3a;
                 border-radius:4px; padding:2px 9px; font-size:0.72rem;
                 display:inline-block; margin:2px; font-family:monospace; }
  .tag-missing { background:#2b0d17; color:#ff6584; border:1px solid #5c1a2e;
                 border-radius:4px; padding:2px 9px; font-size:0.72rem;
                 display:inline-block; margin:2px; font-family:monospace; }

  /* Contact info */
  .contact-info { font-size:0.8rem; color:#9ca3af; margin-top:8px; }

  /* Score bar label */
  .bar-label { font-size:0.78rem; color:#9ca3af; margin-bottom:2px; }

  /* Summary table */
  .summary-table { width:100%; border-collapse:collapse; font-size:0.88rem; }
  .summary-table th {
    background:#1a1d27; color:#9ca3af; text-align:left;
    padding:10px 14px; border-bottom:1px solid #232735;
    font-size:0.75rem; text-transform:uppercase; letter-spacing:.06em;
  }
  .summary-table td { padding:10px 14px; border-bottom:1px solid #1a1d27; color:#e8eaf2; }
  .summary-table tr:hover td { background:#1a1d27; }
  .score-pill {
    display:inline-block; padding:3px 12px; border-radius:20px;
    font-weight:700; font-size:0.82rem;
  }
</style>
""", unsafe_allow_html=True)


#  Sidebar

with st.sidebar:
    st.markdown("## 🎯 ResumeRank")
    st.markdown("AI-powered resume ranking system")
    st.divider()

    st.markdown("### 📋 Job Description")
    jd_text = st.text_area(
        label="Paste the JD here",
        height=280,
        placeholder=(
            "e.g. We are looking for a Python Developer with 3+ years experience.\n"
            "Required skills: Python, Django, REST APIs, SQL, AWS, Docker.\n"
            "Location: Bangalore."
        ),
        label_visibility="collapsed",
    )

    st.markdown("### 📄 Upload Resumes")
    uploaded_files = st.file_uploader(
        "Upload resumes (PDF / DOCX / TXT)",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    if uploaded_files:
        st.success(f"{len(uploaded_files)} file(s) selected")
        for f in uploaded_files:
            st.caption(f"• {f.name}")

    st.divider()
    analyze_btn = st.button("🚀 Analyze & Rank", use_container_width=True, type="primary")

    st.divider()
    st.markdown("**Scoring Weights**")
    st.markdown("""
    | Factor      | Weight |
    |-------------|--------|
    | Skills      | 50%    |
    | Experience  | 25%    |
    | Education   | 10%    |
    | Location    | 15%    |
    """)



#  Main area

st.markdown("# 📊 Resume Ranking Dashboard")
st.markdown("Upload resumes and a job description to get AI-powered candidate rankings.")

# ── helpers ──
def score_color(v: float) -> str:
    if v >= 70: return "#43e97b"
    if v >= 45: return "#f7c948"
    return "#ff6584"

def score_pill(v: float) -> str:
    color = score_color(v)
    bg = color + "22"
    return (
        f'<span class="score-pill" '
        f'style="background:{bg};color:{color};border:1px solid {color}44">'
        f'{v}%</span>'
    )

def tags_html(items: list, cls: str, prefix: str = "") -> str:
    return " ".join(f'<span class="{cls}">{prefix}{s}</span>' for s in items)



#  Analyze

if analyze_btn:
    if not jd_text.strip():
        st.error("⚠️ Please paste a Job Description in the sidebar.")
        st.stop()
    if not uploaded_files:
        st.error("⚠️ Please upload at least one resume.")
        st.stop()

    # Check API health
    try:
        hres = requests.get(f"{API_URL}/health", timeout=5)
        hres.raise_for_status()
    except Exception:
        st.error(
            "❌ Cannot connect to FastAPI backend.\n\n"
            "Make sure it is running:\n```\nuvicorn api:app --reload --port 8000\n```"
        )
        st.stop()

    with st.spinner("Analyzing resumes…"):
        form_data = {"job_description": jd_text}
        files_payload = [
            ("resumes", (f.name, f.getvalue(), f.type or "application/octet-stream"))
            for f in uploaded_files
        ]
        try:
            resp = requests.post(f"{API_URL}/analyze", data=form_data, files=files_payload, timeout=60)
        except requests.exceptions.ConnectionError:
            st.error("Connection refused. Is the FastAPI server running on port 8000?")
            st.stop()

    if resp.status_code != 200:
        detail = resp.json().get("detail", "Unknown error")
        st.error(f"API Error: {detail}")
        st.stop()

    data    = resp.json()
    results = data["results"]
    errors  = data.get("errors", [])

    if errors:
        with st.expander("⚠️ Skipped files"):
            for e in errors:
                st.warning(e)

    st.success(f"✅ Ranked {data['total']} candidate(s) successfully.")

    # Tabs 
    tab1, tab2, tab3 = st.tabs(["🏆 Ranked Cards", "📋 Summary Table", "📈 Score Breakdown"])

    #  Tab 1: Detailed cards 
    with tab1:
        for r in results:
            rank = r["rank"]
            card_cls = "top1" if rank == 1 else ("top2" if rank == 2 else ("top3" if rank == 3 else ""))
            sc   = r["final_score"]
            col_score = score_color(sc)

            match_tags   = tags_html(r.get("matched_skills", [])[:10], "tag-match",   "✓ ")
            missing_tags = tags_html(r.get("missing_skills", [])[:6],  "tag-missing", "✗ ")

            contact_parts = []
            if r.get("email"):    contact_parts.append(f"📧 {r['email']}")
            if r.get("phone"):    contact_parts.append(f"📱 {r['phone']}")
            if r.get("location"): contact_parts.append(f"📍 {r['location']}")
            if r.get("github"):   contact_parts.append(f"🐙 {r['github']}")
            contact_html = "  ·  ".join(contact_parts)

            edu   = ", ".join(r.get("education", [])) or "—"
            exp   = f"{r['experience_years']} yrs" if r['experience_years'] >= 1 else "Fresher"

            st.markdown(f"""
            <div class="rank-card {card_cls}">
              <div class="rank-header">
                <div>
                  <span class="rank-num">#{rank}</span>&nbsp;&nbsp;
                  <span class="cand-name">{r.get('name','Candidate')}</span><br/>
                  <span class="cand-file">{r['filename']}</span>
                </div>
                <div class="big-score" style="color:{col_score}">{sc}%</div>
              </div>

              <div class="contact-info">{contact_html or 'No contact info found'}</div>

              <div style="margin-top:12px">
                {match_tags}
                {missing_tags}
              </div>

              <div style="margin-top:12px;font-size:0.8rem;color:#9ca3af">
                🎓 {edu} &nbsp;|&nbsp; 💼 {exp} experience
              </div>
            </div>
            """, unsafe_allow_html=True)

            # Score bars using Streamlit's native progress
            with st.expander(f"Score breakdown — {r.get('name','Candidate')}"):
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Skills (50%)",     f"{r['skill_score']}%")
                c2.metric("Experience (25%)", f"{r['exp_score']}%")
                c3.metric("Education (10%)",  f"{r['edu_score']}%")
                c4.metric("Location (15%)",   f"{r['loc_score']}%")

                st.markdown("**Skills match**")
                st.progress(int(r["skill_score"]))
                st.markdown("**Experience match**")
                st.progress(int(r["exp_score"]))
                st.markdown("**Education match**")
                st.progress(int(r["edu_score"]))
                st.markdown("**Location match**")
                st.progress(int(r["loc_score"]))

    # Tab 2: Summary table 
    with tab2:
        st.markdown("### Candidate Summary")

        rows = []
        for r in results:
            rows.append({
                "Rank":       r["rank"],
                "Name":       r.get("name", "Unknown"),
                "File":       r["filename"],
                "Skills":     ", ".join(r.get("skills", [])[:6]),
                "Experience": f"{r['experience_years']} yrs" if r['experience_years'] >= 1 else "Fresher",
                "Education":  ", ".join(r.get("education", [])) or "—",
                "Location":   r.get("location", "—") or "—",
                "Score":      r["final_score"],
            })

        df = pd.DataFrame(rows)

        # Build HTML table
        table_rows = ""
        for _, row in df.iterrows():
            sc   = row["Score"]
            pill = score_pill(sc)
            table_rows += f"""
            <tr>
              <td><b>#{int(row['Rank'])}</b></td>
              <td>{row['Name']}</td>
              <td style="font-family:monospace;font-size:.75rem">{row['File']}</td>
              <td style="font-size:.78rem">{row['Skills']}</td>
              <td>{row['Experience']}</td>
              <td>{row['Education']}</td>
              <td>{row['Location']}</td>
              <td>{pill}</td>
            </tr>"""

        st.markdown(f"""
        <table class="summary-table">
          <thead>
            <tr>
              <th>Rank</th><th>Name</th><th>File</th>
              <th>Top Skills</th><th>Experience</th>
              <th>Education</th><th>Location</th><th>Score</th>
            </tr>
          </thead>
          <tbody>{table_rows}</tbody>
        </table>
        """, unsafe_allow_html=True)

        st.divider()
        # CSV download
        csv = df.to_csv(index=False)
        st.download_button(
            "⬇️ Download CSV",
            data=csv,
            file_name="ranked_candidates.csv",
            mime="text/csv",
        )

    # Tab 3: Score breakdown chart
    with tab3:
        st.markdown("### Score Breakdown by Candidate")

        names  = [r.get("name", r["filename"])[:20] for r in results]
        skills = [r["skill_score"]  for r in results]
        exps   = [r["exp_score"]    for r in results]
        edus   = [r["edu_score"]    for r in results]
        locs   = [r["loc_score"]    for r in results]
        finals = [r["final_score"]  for r in results]

        chart_df = pd.DataFrame({
            "Candidate":  names,
            "Skills 50%": skills,
            "Exp 25%":    exps,
            "Edu 10%":    edus,
            "Loc 15%":    locs,
            "Final":      finals,
        }).set_index("Candidate")

        st.bar_chart(chart_df[["Skills 50%", "Exp 25%", "Edu 10%", "Loc 15%"]])

        st.divider()
        st.markdown("### Final Scores")
        st.bar_chart(pd.DataFrame({"Final Score": finals}, index=names))

        st.divider()
        st.markdown("### JD Analysis")
        jd_info = results[0] if results else {}
        col1, col2, col3 = st.columns(3)
        col1.metric("Required Skills",     len(jd_info.get("jd_skills", [])))
        col2.metric("Required Experience", f"{jd_info.get('jd_years', 0)} yrs")
        col3.metric("Preferred Location",  jd_info.get("jd_location", "Not specified") or "Not specified")

        if jd_info.get("jd_skills"):
            st.markdown("**Skills required by JD:**")
            st.markdown(" ".join(
                f'<span class="tag-match">{s}</span>' for s in jd_info["jd_skills"]
            ), unsafe_allow_html=True)



#  Default state (no analysis yet)

else:
    st.info("👈 Paste a Job Description and upload resumes in the sidebar, then click **Analyze & Rank**.")

    col1, col2, col3 = st.columns(3)
    col1.metric("Supported Formats",  "PDF, DOCX, TXT")
    col2.metric("Max Resumes",        "50–100 at once")
    col3.metric("No API Key Needed",  "100% Local")

    st.divider()
    st.markdown("### How it works")
    st.markdown("""
    1. **Upload** multiple resumes (PDF / DOCX / TXT)
    2. **Paste** the Job Description
    3. System **parses** each resume — name, email, phone, skills, experience, education, location
    4. **Scores** each resume against the JD using a weighted algorithm
    5. **Ranks** candidates and shows detailed breakdown
    """)