# backend/main.py

import os
import re
import PyPDF2
import docx
import groq
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pydantic import BaseModel

# Load environment variables from .env file
load_dotenv()

# --- Configure the Groq API ---
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("No GROQ_API_KEY found. Please set it in your .env file.")
client = groq.Groq(api_key=GROQ_API_KEY)

app = FastAPI()

# --- CORS Middleware ---
origins = ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Pydantic Models ---
class AnalysisRequest(BaseModel):
    resume_text: str
    job_description: str


# --- Helper Functions ---
def extract_text_from_pdf(file) -> str:
    try:
        pdf_reader = PyPDF2.PdfReader(file)
        text = "".join(page.extract_text() or "" for page in pdf_reader.pages)
        return text
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading PDF: {e}")


def extract_text_from_docx(file) -> str:
    try:
        doc = docx.Document(file)
        text = "\n".join([para.text for para in doc.paragraphs])
        return text
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading DOCX: {e}")


# --- AI Prompts ---

# --- NEW, MORE AGGRESSIVE OPTIMIZATION PROMPT ---
OPTIMIZE_PROMPT_TEMPLATE = """
You are a resume-rewriting AI. Your only function is to take the user's resume and a job description, and output a new, optimized resume text.

*CRITICAL RULE: Your response MUST be ONLY the rewritten resume text. Do not provide any commentary, explanations, introductions, or summaries of what you did. Start directly with the candidate's name.*

*Original Resume Text:*
{resume_text}

*Job Description:*
{job_description}

---

*Rewrite Instructions:*

1.  *Summary:* Rewrite the summary to perfectly match the job title and key skills mentioned in the job description.
2.  *Skills Section:* Reorganize the technical skills into logical categories like "Languages", "Developer Tools", "Data & Machine Learning", etc.
3.  *Experience/Projects:* Rephrase bullet points to start with strong action verbs and highlight software engineering achievements. Do not invent metrics or numbers.
4.  *Final Output:* Ensure the final output is only the rewritten resume text and nothing else.
"""

EXTRACT_KEYWORDS_PROMPT = """
Based on the following job description, identify the 15 most important technical skills and keywords.
Return them as a single, comma-separated string. For example: "Python,React,SQL,AWS,Docker".
Do not include any other text or explanation.

Job Description:
{job_description}
"""


# --- API Endpoints ---

@app.get("/")
def read_root():
    return {"message": "AI Career Co-pilot Backend is running!"}


@app.post("/analyze")
async def analyze_resume(request: AnalysisRequest):
    try:
        prompt = EXTRACT_KEYWORDS_PROMPT.format(job_description=request.job_description)
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}]
        )
        keyword_str = response.choices[0].message.content
        keywords = [kw.strip().lower() for kw in keyword_str.split(',') if kw.strip()]
        if not keywords:
            raise HTTPException(status_code=500, detail="Could not extract keywords.")

        resume_lower = request.resume_text.lower()
        matched_keywords = [kw.title() for kw in keywords if re.search(r'\b' + re.escape(kw) + r'\b', resume_lower)]
        missing_keywords = [kw.title() for kw in keywords if kw.title() not in matched_keywords]

        score = round((len(matched_keywords) / len(keywords)) * 100) if keywords else 0

        return {
            "score": score,
            "matched_keywords": matched_keywords,
            "missing_keywords": missing_keywords
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred during analysis: {e}")


@app.post("/personalize")
async def personalize_resume(
        job_description: str = Form(...),
        resume_file: UploadFile = File(...)
):
    file_extension = resume_file.filename.split(".")[-1].lower()
    resume_text = ""
    if file_extension == "pdf":
        resume_text = extract_text_from_pdf(resume_file.file)
    elif file_extension == "docx":
        resume_text = extract_text_from_docx(resume_file.file)
    else:
        raise HTTPException(status_code=400, detail="Unsupported file type.")

    if not resume_text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text.")

    prompt = OPTIMIZE_PROMPT_TEMPLATE.format(resume_text=resume_text, job_description=job_description)

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}]
        )
        optimized_text = response.choices[0].message.content
        return {"original_resume": resume_text, "optimized_resume": optimized_text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred with the AI model: {e}")