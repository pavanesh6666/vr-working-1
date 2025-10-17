# frontend/app.py

import streamlit as st
import requests

# --- Page Configuration ---
st.set_page_config(
    page_title="AI Career Co-pilot",
    page_icon="🚀",
    layout="wide",
)

# --- App Title & Description ---
st.title("🚀 AI Career Co-pilot")
st.write(
    "Upload your resume, paste a job description, and our AI will perform a deep analysis and optimization to beat the ATS!")

# --- Backend API Endpoints (CORRECTED) ---
ANALYZE_URL = "http://127.0.0.1:8000/analyze"  # <-- THE FIX IS HERE
PERSONALIZE_URL = "http://127.0.0.1:8000/personalize"

# --- Session State Initialization ---
if 'analysis_result' not in st.session_state:
    st.session_state.analysis_result = None
if 'optimization_result' not in st.session_state:
    st.session_state.optimization_result = None
if 'analysis_triggered' not in st.session_state:
    st.session_state.analysis_triggered = False

# --- UI Layout ---
col1, col2 = st.columns(2)

with col1:
    st.header("1. Your Resume")
    resume_file = st.file_uploader("Upload your resume (.pdf or .docx)", type=['pdf', 'docx'], key="resume_uploader")

with col2:
    st.header("2. Job Description")
    job_description = st.text_area("Paste the job description here", height=255, key="jd_input")

st.divider()

# --- Button Logic ---
if st.button("🔬 Analyze My Resume", use_container_width=True):
    if resume_file is not None and job_description:
        st.session_state.analysis_triggered = True
        with st.spinner("Performing X-Ray Analysis... Please wait."):
            try:
                files_for_text_extract = {'resume_file': (resume_file.name, resume_file.getvalue(), resume_file.type)}
                text_response = requests.post(PERSONALIZE_URL, files=files_for_text_extract,
                                              data={'job_description': 'extract_text'})

                if text_response.status_code == 200:
                    original_resume_text = text_response.json().get("original_resume")

                    analysis_payload = {"resume_text": original_resume_text, "job_description": job_description}
                    analysis_response = requests.post(ANALYZE_URL, json=analysis_payload)

                    if analysis_response.status_code == 200:
                        st.session_state.analysis_result = analysis_response.json()
                    else:
                        st.error("Analysis failed.")
                        st.json(analysis_response.json())
                else:
                    st.error("Failed to read resume file.")
                    st.json(text_response.json())

            except requests.exceptions.RequestException as e:
                st.error(f"Connection to backend failed: {e}")
    else:
        st.warning("Please upload a resume and paste a job description first.")

# --- "X-Ray" Analysis Section ---
if st.session_state.analysis_triggered and st.session_state.analysis_result:
    st.header("🔬 X-Ray Analysis Results")
    res = st.session_state.analysis_result
    score = res.get("score", 0)
    st.progress(score, text=f"*ATS Keyword Match Score: {score}%*")

    key_col1, key_col2 = st.columns(2)
    with key_col1:
        st.subheader("✅ Matched Keywords")
        st.success(", ".join(res.get("matched_keywords", [])))
    with key_col2:
        st.subheader("❌ Missing Keywords")
        st.warning(", ".join(res.get("missing_keywords", [])))

    st.divider()

    if st.button("✨ Optimize My Resume!", use_container_width=True, type="primary"):
        with st.spinner("Optimizing your resume with our AI... This might take a moment..."):
            try:
                if resume_file:
                    files_for_optimize = {'resume_file': (resume_file.name, resume_file.getvalue(), resume_file.type)}
                    data_for_optimize = {'job_description': job_description}

                    response = requests.post(PERSONALIZE_URL, files=files_for_optimize, data=data_for_optimize)

                    if response.status_code == 200:
                        st.session_state.optimization_result = response.json()
                    else:
                        st.error("Optimization failed.")
                        st.json(response.json())
                else:
                    st.warning("Please ensure your resume file is still uploaded.")
            except requests.exceptions.RequestException as e:
                st.error(f"Connection to backend failed: {e}")

# --- Side-by-side Comparison Display ---
if st.session_state.optimization_result:
    st.header("✅ Optimization Complete!")
    st.write("Below is a comparison of your original resume and the new, AI-powered version.")

    res = st.session_state.optimization_result
    original_resume = res.get("original_resume", "Could not load original resume.")
    optimized_resume = res.get("optimized_resume", "Could not load optimized resume.")

    comp_col1, comp_col2 = st.columns(2)
    with comp_col1:
        st.subheader("Before")
        st.text_area("Original Resume", value=original_resume, height=600, key="original_resume_text")
    with comp_col2:
        st.subheader("After (ATS Optimized)")
        st.text_area("Optimized Resume", value=optimized_resume, height=600, key="optimized_resume_text")