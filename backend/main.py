# # backend/main.py

# from fastapi import FastAPI, UploadFile, File, Form
# import shutil
# import os
# from doc_analyzer import get_answer_from_doc # Import our new function

# app = FastAPI()

# # Create a directory to store uploaded files temporarily
# UPLOAD_DIR = "temp_uploads"
# os.makedirs(UPLOAD_DIR, exist_ok=True)

# @app.get("/")
# def read_root():
#     return {"message": "Legal Demystifier AI is running!"}

# @app.post("/analyze")
# async def analyze_document(
#     question: str = Form(...),
#     file: UploadFile = File(...)
# ):
#     # Save the uploaded file temporarily
#     file_path = os.path.join(UPLOAD_DIR, file.filename)
#     with open(file_path, "wb") as buffer:
#         shutil.copyfileobj(file.file, buffer)

#     # Get the answer from our RAG function
#     answer = get_answer_from_doc(pdf_path=file_path, question=question)

#     # Clean up the temporary file
#     os.remove(file_path)

#     return {"answer": answer}

# backend/main.py

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware # Import CORS Middleware
import shutil
import os
from pydantic import BaseModel
from typing import List, Dict, Any

class RiskInput(BaseModel):
    risk_text: str

class SimulationTurnInput(BaseModel):
    scenario: str
    user_role: str
    document_context: str
    history: List[Dict[str, Any]]

class FeedbackInput(BaseModel):
    history: List[Dict[str, Any]]

# Import all our new functions from doc_analyzer
from doc_analyzer import (
    get_answer_from_doc,
    get_summary,
    get_risk_analysis,
    get_clause_grading,
    get_negotiation_points,
    get_simulation_feedback,
    run_simulation_turn,
    get_visual_analysis
)

app = FastAPI()

# --- CORS MIDDLEWARE ---
# This is crucial for allowing your frontend (running on localhost:3000)
# to communicate with your backend (running on localhost:8000).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"], # The origin of your Next.js app
    allow_credentials=True,
    allow_methods=["*"], # Allow all methods
    allow_headers=["*"], # Allow all headers
)

UPLOAD_DIR = "temp_uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Helper function to save and process a file
def process_file(file: UploadFile, analysis_function, **kwargs):
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Call the provided analysis function with the file path and any other args
        result = analysis_function(pdf_path=file_path, **kwargs)
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)
    return result

# --- API ENDPOINTS ---

@app.post("/chat")
async def chat_with_doc(question: str = Form(...), file: UploadFile = File(...)):
    answer = process_file(file, get_answer_from_doc, question=question)
    return {"answer": answer}

@app.post("/summary")
async def summarize_doc(file: UploadFile = File(...)):
    summary = process_file(file, get_summary)
    return {"summary": summary}

@app.post("/risk-analysis")
async def analyze_risk_doc(file: UploadFile = File(...)):
    risk_analysis = process_file(file, get_risk_analysis)
    return {"risk_analysis": risk_analysis}

@app.post("/grade-clauses")
async def grade_clauses_doc(file: UploadFile = File(...)):
    clause_grading = process_file(file, get_clause_grading)
    return {"clause_grading": clause_grading}

@app.post("/negotiate")
async def negotiate_points(risk_input: RiskInput):
    negotiation_advice = get_negotiation_points(risky_clauses_text=risk_input.risk_text)
    return {"negotiation_points": negotiation_advice}

@app.post("/simulation/turn")
async def simulation_turn(sim_input: SimulationTurnInput):
    ai_response = run_simulation_turn(
        scenario=sim_input.scenario,
        user_role=sim_input.user_role,
        document_context=sim_input.document_context,
        history=sim_input.history
    )
    return {"ai_response": ai_response}

@app.post("/simulation/feedback")
async def simulation_feedback(feedback_input: FeedbackInput):
    # Convert the list of dicts into a single string transcript
    transcript = "\n".join([f"{msg['role']}: {msg['content']}" for msg in feedback_input.history])
    feedback = get_simulation_feedback(conversation_history=transcript)
    return {"feedback": feedback}

@app.post("/visual-analysis")
async def visual_analysis_doc(file: UploadFile = File(...)):
    visual_report = process_file(file, get_visual_analysis)
    return {"visual_analysis": visual_report}