# import os
# from dotenv import load_dotenv

# from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
# from langchain_community.vectorstores import FAISS
# from langchain_community.document_loaders import PyPDFLoader, UnstructuredPDFLoader
# from langchain.text_splitter import RecursiveCharacterTextSplitter
# from langchain.chains.question_answering import load_qa_chain
# from langchain.prompts import PromptTemplate
# from langchain.chains.llm import LLMChain

# # OCR imports
# from pdf2image import convert_from_path
# import pytesseract

# load_dotenv()
# google_api_key = os.getenv("GOOGLE_API_KEY")


# # --- HELPER FUNCTION: OCR Extraction ---
# def ocr_extract_text(pdf_path: str):
#     """Extract text from image-based PDFs using OCR (pytesseract)."""
#     pages = convert_from_path(pdf_path)  # Convert PDF pages → images
#     text_content = []
#     for i, page in enumerate(pages, start=1):
#         text = pytesseract.image_to_string(page)
#         if text.strip():
#             text_content.append(text)
#         print(f"OCR processed page {i}, extracted {len(text)} characters")
#     return "\n".join(text_content) if text_content else None


# # --- SHARED HELPER FUNCTION ---
# def load_and_split_pdf(pdf_path: str):
#     """
#     Loads a PDF and splits it into chunks.
#     Hybrid Mode:
#       1. Try PyPDFLoader (fast, text-based PDFs)
#       2. If empty → Try UnstructuredPDFLoader
#       3. If still empty → OCR fallback
#     """
#     try:
#         # Step 1: Try PyPDFLoader
#         try:
#             loader = PyPDFLoader(pdf_path)
#             pages = loader.load()
#         except Exception as e:
#             print(f"⚠️ PyPDFLoader failed: {e}")
#             pages = []

#         # Step 2: If PyPDFLoader gave nothing, try Unstructured
#         if not pages or all(not p.page_content.strip() for p in pages):
#             try:
#                 loader = UnstructuredPDFLoader(pdf_path)
#                 pages = loader.load()
#             except Exception as e:
#                 print(f"⚠️ UnstructuredPDFLoader failed: {e}")
#                 pages = []

#         # Step 3: If still no text, fallback to OCR
#         if not pages or all(not p.page_content.strip() for p in pages):
#             print("⚠️ Falling back to OCR (pytesseract)... this may take time.")
#             text = ocr_extract_text(pdf_path)
#             if not text:
#                 return None
#             text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
#             return text_splitter.create_documents([text])

#         # If we got here, we have text → split it
#         text_splitter = RecursiveCharacterTextSplitter(chunk_size=10000, chunk_overlap=1000)
#         return text_splitter.split_documents(pages)

#     except Exception as e:
#         print(f"Error loading PDF: {e}")
#         return None


# # --- FEATURE 1: LEGAL-GPT (CHAT) ---
# def get_answer_from_doc(pdf_path: str, question: str):
#     docs = load_and_split_pdf(pdf_path)
#     print("Docs loaded:", len(docs) if docs else 0)

#     if not docs:
#         return "Sorry, I could not extract any text from the provided PDF."

#     try:
#         embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
#         db = FAISS.from_documents(docs, embeddings)
#         relevant_docs = db.similarity_search(question, k=2)

#         llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.2)
#         chain = load_qa_chain(llm, chain_type="stuff")
#         input_data = {"input_documents": relevant_docs, "question": question}
#         response = chain(input_data)

#         return response.get('output_text', 'Could not find an answer.')
#     except Exception as e:
#         print(f"An error occurred in get_answer_from_doc: {e}")
#         return "Sorry, an unexpected error occurred."


# # --- A General Purpose Analyzer Function for Other Features ---
# def analyze_text_with_prompt(docs, prompt_template, input_variable):
#     """Analyze text using a specific prompt."""
#     try:
#         full_text = "\n".join([doc.page_content for doc in docs])

#         llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.1)
#         prompt = PromptTemplate(template=prompt_template, input_variables=[input_variable])
#         chain = LLMChain(llm=llm, prompt=prompt)

#         response = chain.invoke({input_variable: full_text})
#         return response.get('text', 'Analysis could not be completed.')
#     except Exception as e:
#         print(f"An error occurred in analyze_text_with_prompt: {e}")
#         return "Sorry, an unexpected error occurred."


# # --- FEATURE 2: TL;DR GENERATOR (SUMMARY) ---
# def get_summary(pdf_path: str):
#     docs = load_and_split_pdf(pdf_path)
#     print("Docs loaded:", len(docs) if docs else 0)

#     if not docs:
#         return "Sorry, I could not extract any text from the provided PDF."

#     prompt = """
#     You are an expert legal assistant. Your task is to create a concise, easy-to-read "TL;DR" (Too Long; Didn't Read) summary of the following legal document.
#     Structure the summary with the following sections using Markdown formatting:
#     - **Who's Involved:** Identify the main parties.
#     - **What's the Point?:** A one-sentence explanation of the document's purpose.
#     - **Your Key Obligations:** A bulleted list of the primary responsibilities and duties for the main party.
#     - **Key Numbers & Dates:** Extract all critical dates, monetary values, and deadlines into a single bulleted list.

#     Here is the document text:
#     "{document_text}"
#     """
#     return analyze_text_with_prompt(docs, prompt, "document_text")


# # --- FEATURE 3: RISK RADAR ---
# def get_risk_analysis(pdf_path: str):
#     docs = load_and_split_pdf(pdf_path)
#     print("Docs loaded:", len(docs) if docs else 0)

#     if not docs:
#         return "Sorry, I could not extract any text from the provided PDF."

#     prompt = """
#     You are a meticulous risk analysis expert specializing in legal contracts. Your task is to scan the following document and identify potential risks.
#     Categorize each identified risk using one of the following labels: [High Risk], [Medium Risk], [Low Risk].
#     For each risk, provide the exact quote from the document and a brief, simple explanation of why it's a risk.
#     If no significant risks are found, state "No significant risks were identified."

#     Format your output clearly using Markdown. Example:
#     **[High Risk]**
#     > "The tenant agrees to waive their right to a trial by jury..."
#     *Explanation:* This clause removes your right to sue the landlord in court before a jury, which is a significant legal right.

#     Here is the document text:
#     "{document_text}"
#     """
#     return analyze_text_with_prompt(docs, prompt, "document_text")


# import os
# import io
# from dotenv import load_dotenv
# import json

# from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
# from langchain_community.vectorstores import FAISS
# from langchain.text_splitter import RecursiveCharacterTextSplitter
# from langchain.chains.question_answering import load_qa_chain
# from langchain.prompts import PromptTemplate
# from langchain.chains.llm import LLMChain

# # OCR + PDF parsing
# import fitz  # PyMuPDF
# import pytesseract
# from PIL import Image

# load_dotenv()
# google_api_key = os.getenv("GOOGLE_API_KEY")


# # --- HELPER FUNCTION: Hybrid Extraction (Text + OCR) ---
# def extract_text_pymupdf(pdf_path: str):
#     """Extract text using PyMuPDF, fallback to OCR for scanned/image pages."""
#     doc = fitz.open(pdf_path)
#     all_text = []

#     for page_num in range(len(doc)):
#         page = doc[page_num]
#         text = page.get_text("text")

#         if text.strip():
#             print(f"✅ Page {page_num+1}: extracted {len(text)} chars (text mode)")
#             all_text.append(text)
#         else:
#             print(f"⚠️ Page {page_num+1} has no text, running OCR...")
#             pix = page.get_pixmap()
#             img = Image.open(io.BytesIO(pix.tobytes("png")))
#             ocr_text = pytesseract.image_to_string(img)
#             if ocr_text.strip():
#                 print(f"✅ Page {page_num+1}: extracted {len(ocr_text)} chars (OCR mode)")
#                 all_text.append(ocr_text)

#     return "\n".join(all_text) if all_text else None


# def load_and_split_pdf(pdf_path: str):
#     """Extracts and splits PDF text into LangChain Documents."""
#     try:
#         text = extract_text_pymupdf(pdf_path)
#         if not text:
#             print("❌ No text extracted (even OCR).")
#             return None

#         text_splitter = RecursiveCharacterTextSplitter(chunk_size=10000, chunk_overlap=1000)
#         return text_splitter.create_documents([text])
#     except Exception as e:
#         print(f"Error loading PDF: {e}")
#         return None


# # --- FEATURE 1: LEGAL-GPT (CHAT) ---
# def get_answer_from_doc(pdf_path: str, question: str):
#     docs = load_and_split_pdf(pdf_path)
#     print("Docs loaded:", len(docs) if docs else 0)

#     if not docs:
#         return "Sorry, I could not extract any text from the provided PDF."

#     try:
#         embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
#         db = FAISS.from_documents(docs, embeddings)
#         relevant_docs = db.similarity_search(question, k=2)

#         llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.2)
#         chain = load_qa_chain(llm, chain_type="stuff")
#         input_data = {"input_documents": relevant_docs, "question": question}
#         response = chain(input_data)

#         return response.get('output_text', 'Could not find an answer.')
#     except Exception as e:
#         print(f"An error occurred in get_answer_from_doc: {e}")
#         return "Sorry, an unexpected error occurred."


# # --- A General Purpose Analyzer Function for Other Features ---
# def analyze_text_with_prompt(docs, prompt_template, input_variable):
#     """Analyze text using a specific prompt."""
#     try:
#         full_text = "\n".join([doc.page_content for doc in docs])

#         llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.1)
#         prompt = PromptTemplate(template=prompt_template, input_variables=[input_variable])
#         chain = LLMChain(llm=llm, prompt=prompt)

#         response = chain.invoke({input_variable: full_text})
#         return response.get('text', 'Analysis could not be completed.')
#     except Exception as e:
#         print(f"An error occurred in analyze_text_with_prompt: {e}")
#         return "Sorry, an unexpected error occurred."


# # --- FEATURE 2: TL;DR GENERATOR (SUMMARY) ---
# def get_summary(pdf_path: str):
#     docs = load_and_split_pdf(pdf_path)
#     print("Docs loaded:", len(docs) if docs else 0)

#     if not docs:
#         return "Sorry, I could not extract any text from the provided PDF."

#     prompt = """
#     You are an expert legal assistant. Your task is to create a concise, easy-to-read "TL;DR" (Too Long; Didn't Read) summary of the following legal document.
#     Structure the summary with the following sections using Markdown formatting:
#     - **Who's Involved:** Identify the main parties.
#     - **What's the Point?:** A one-sentence explanation of the document's purpose.
#     - **Your Key Obligations:** A bulleted list of the primary responsibilities and duties for the main party.
#     - **Key Numbers & Dates:** Extract all critical dates, monetary values, and deadlines into a single bulleted list.

#     Here is the document text:
#     "{document_text}"
#     """
#     return analyze_text_with_prompt(docs, prompt, "document_text")


# # --- FEATURE 3: RISK RADAR ---
# def get_risk_analysis(pdf_path: str):
#     docs = load_and_split_pdf(pdf_path)
#     if not docs:
#         # Return a specific structure for errors
#         return {"data": None, "text": "Sorry, I could not extract any text from the provided PDF."}

#     prompt = """
#     You are a meticulous risk analysis expert. Your task is to perform a two-part analysis of the following legal document.

#     **PART 1: DATA EXPORT**
#     First, provide a JSON object containing your overall assessment. The JSON object must have three keys:
#     1. "risk_score": An integer between 0 (no risk) and 100 (extreme risk).
#     2. "risk_counts": A JSON object with the exact keys "High", "Medium", and "Low", showing the count of each risk type.
#     3. "risk_categories": A JSON object showing the count of risks per category (e.g., "Financial", "Liability", "Termination", "Confidentiality").

#     **PART 2: DETAILED ANALYSIS**
#     After the JSON object, add a delimiter `---` and then provide your detailed, text-based risk analysis as before. Categorize each risk as [High Risk], [Medium Risk], or [Low Risk], provide the quote, and explain the risk.

#     EXAMPLE OUTPUT:
#     ```json
#     {
#       "risk_score": 78,
#       "risk_counts": { "High": 1, "Medium": 2, "Low": 0 },
#       "risk_categories": { "Financial": 2, "Liability": 1 }
#     }
#     ```
#     ---
#     **[High Risk]**
#     > "The tenant agrees to waive their right to a trial by jury..."
#     *Explanation:* This removes your right to sue in court.

#     Here is the document text:
#     "{document_text}"
#     """
    
#     # We use the existing analyzer, but now we need to parse its output
#     raw_response_text = analyze_text_with_prompt(docs, prompt, "document_text")

#     try:
#         # Split the response into the JSON part and the Text part
#         json_part_str, text_part = raw_response_text.split('---', 1)
        
#         # Clean up and parse the JSON part
#         # The AI might wrap the JSON in ```json ... ```, so we clean that up.
#         json_part_str = json_part_str.strip().replace('```json', '').replace('```', '').strip()
#         data = json.loads(json_part_str)
        
#         # Return the structured object
#         return {"data": data, "text": text_part.strip()}
#     except (ValueError, json.JSONDecodeError) as e:
#         print(f"Error parsing AI response: {e}")
#         # If parsing fails, return the raw text so the user still sees something
#         return {"data": None, "text": raw_response_text}


#     # --- FEATURE 4: CLAUSE GRADER ---
# def get_clause_grading(pdf_path: str):
#     docs = load_and_split_pdf(pdf_path)
#     if not docs:
#         return "Sorry, I could not extract any text from the provided PDF."

#     prompt = """
#     You are a senior legal analyst. Your task is to review the following legal document, identify the most critical clauses, and grade their fairness.
    
#     For each critical clause you identify (like Liability, Termination, Payment Terms, Confidentiality, etc.), provide the following in a structured Markdown format:
#     1.  **Clause Type:** The name of the clause.
#     2.  **Grade:** Your assessment, using one of three labels: "✔️ Standard", "⚠️ Negotiable", or "❌ Unfavorable".
#     3.  **Quote:** The exact text from the clause.
#     4.  **Reasoning:** A simple, one-sentence explanation for your grade.
    
#     Example:
#     ### Termination Clause
#     - **Grade:** ⚠️ Negotiable
#     - **Quote:** "This agreement can be terminated by Party A with a 7-day written notice."
#     - **Reasoning:** A 7-day notice period is quite short and may not provide enough time to find an alternative, so you might want to negotiate for a 30-day period.

#     Here is the document text:
#     "{document_text}"
#     """
#     return analyze_text_with_prompt(docs, prompt, "document_text")

# # --- STANDOUT FEATURE 1: NEGOTIATION POINT GENERATOR ---
# def get_negotiation_points(risky_clauses_text: str):
#     """Generates actionable negotiation points based on a list of identified risks."""
#     try:
#         # This function does not need to read a PDF, it works on the text from the risk analysis
#         prompt_template = """
#         You are a world-class negotiation coach and legal strategist. Your client has provided you with a list of risks identified in a contract.
#         Your task is to transform this list of risks into actionable, polite, and professional negotiation points.

#         For each risk provided, generate a corresponding "Suggested Talking Point" that your client can use in a conversation or email.
#         Frame the suggestions to be constructive and aim for a win-win outcome.

#         Here is the list of identified risks:
#         "{risks_text}"

#         Generate the talking points now.
#         """
        
#         llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.3)
#         prompt = PromptTemplate(template=prompt_template, input_variables=["risks_text"])
#         chain = LLMChain(llm=llm, prompt=prompt)

#         response = chain.invoke({"risks_text": risky_clauses_text})
#         return response.get('text', 'Could not generate negotiation points.')
        
#     except Exception as e:
#         print(f"An error occurred in get_negotiation_points: {e}")
#         return "Sorry, an unexpected error occurred while generating negotiation points."
    

import os
import io
import json
from dotenv import load_dotenv

# --- LangChain Core Imports (Modern Syntax) ---
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

# --- LangChain Community & Provider Imports ---
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_community.vectorstores import FAISS
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.chains.question_answering import load_qa_chain

# --- OCR + PDF parsing Imports ---
import fitz  # PyMuPDF
import pytesseract
from PIL import Image

load_dotenv()
google_api_key = os.getenv("GOOGLE_API_KEY")


# --- HELPER FUNCTION: Hybrid Extraction (Your upgraded version - NO CHANGES NEEDED) ---
def extract_text_pymupdf(pdf_path: str):
    """Extract text using PyMuPDF, fallback to OCR for scanned/image pages."""
    doc = fitz.open(pdf_path)
    all_text = []
    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text("text")
        if text.strip():
            print(f"✅ Page {page_num+1}: extracted {len(text)} chars (text mode)")
            all_text.append(text)
        else:
            print(f"⚠️ Page {page_num+1} has no text, running OCR...")
            pix = page.get_pixmap()
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            ocr_text = pytesseract.image_to_string(img)
            if ocr_text.strip():
                print(f"✅ Page {page_num+1}: extracted {len(ocr_text)} chars (OCR mode)")
                all_text.append(ocr_text)
    return "\n".join(all_text) if all_text else None


def load_and_split_pdf(pdf_path: str):
    """Extracts and splits PDF text into LangChain Documents."""
    try:
        text = extract_text_pymupdf(pdf_path)
        if not text:
            print("❌ No text extracted (even OCR).")
            return None
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=10000, chunk_overlap=1000)
        return text_splitter.create_documents([text])
    except Exception as e:
        print(f"Error loading PDF: {e}")
        return None


# --- A General Purpose Analyzer Function (UPGRADED to LCEL) ---
def analyze_text_with_prompt(docs, prompt_template, input_variable):
    """Analyze text using a specific prompt with modern LCEL syntax."""
    try:
        full_text = "\n".join([doc.page_content for doc in docs])
        llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.1)
        prompt = PromptTemplate(template=prompt_template, input_variables=[input_variable])
        
        # FIX #1: Replaced deprecated LLMChain with modern LCEL syntax
        chain = prompt | llm | StrOutputParser()
        
        response = chain.invoke({input_variable: full_text})
        return response
    except Exception as e:
        print(f"An error occurred in analyze_text_with_prompt: {e}")
        return "Sorry, an unexpected error occurred."

# --- FEATURE 3: RISK RADAR (FIXED PROMPT and PARSING) ---
def get_risk_analysis(pdf_path: str):
    docs = load_and_split_pdf(pdf_path)
    if not docs:
        return {"data": None, "text": "Sorry, I could not extract any text from the provided PDF."}

    # FIX #2: Escaped all curly braces in the JSON example with double braces {{ }}
    prompt = """
    You are a meticulous risk analysis expert. Your task is to perform a two-part analysis of the following legal document.

    **PART 1: DATA EXPORT**
    First, provide a JSON object containing your overall assessment. The JSON object must have three keys:
    1. "risk_score": An integer between 0 (no risk) and 100 (extreme risk).
    2. "risk_counts": A JSON object with the exact keys "High", "Medium", and "Low", showing the count of each risk type.
    3. "risk_categories": A JSON object showing the count of risks per category (e.g., "Financial", "Liability", "Termination", "Confidentiality").

    **PART 2: DETAILED ANALYSIS**
    After the JSON object, add a delimiter `---` and then provide your detailed, text-based risk analysis as before.

    EXAMPLE OUTPUT:
    ```json
    {{
      "risk_score": 78,
      "risk_counts": {{ "High": 1, "Medium": 2, "Low": 0 }},
      "risk_categories": {{ "Financial": 2, "Liability": 1 }}
    }}
    ```
    ---
    **[High Risk]**
    > "The tenant agrees to waive their right to a trial by jury..."
    *Explanation:* This removes your right to sue in court.

    Here is the document text:
    "{document_text}"
    """
    
    raw_response_text = analyze_text_with_prompt(docs, prompt, "document_text")

    # FIX #3: Made the parsing logic safer to prevent crashes
    if '---' in raw_response_text:
        try:
            json_part_str, text_part = raw_response_text.split('---', 1)
            json_part_str = json_part_str.strip().replace('```json', '').replace('```', '').strip()
            data = json.loads(json_part_str)
            return {"data": data, "text": text_part.strip()}
        except (ValueError, json.JSONDecodeError) as e:
            print(f"Error parsing AI response: {e}")
            return {"data": None, "text": raw_response_text}
    else:
        print("Warning: AI response was missing the '---' delimiter.")
        return {"data": None, "text": raw_response_text}


# --- STANDOUT FEATURE 1: NEGOTIATION POINT GENERATOR (UPGRADED to LCEL) ---
def get_negotiation_points(risky_clauses_text: str):
    """Generates actionable negotiation points based on a list of identified risks."""
    try:
        prompt_template = """
        You are a world-class negotiation coach and legal strategist. Your client has provided you with a list of risks identified in a contract.
        Your task is to transform this list of risks into actionable, polite, and professional negotiation points.

        For each risk provided, generate a corresponding "Suggested Talking Point" that your client can use in a conversation or email.
        Frame the suggestions to be constructive and aim for a win-win outcome.

        Here is the list of identified risks:
        "{risks_text}"

        Generate the talking points now.
        """
        
        llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.3)
        prompt = PromptTemplate(template=prompt_template, input_variables=["risks_text"])
        
        # FIX #4: Replaced deprecated LLMChain with modern LCEL syntax
        chain = prompt | llm | StrOutputParser()

        response = chain.invoke({"risks_text": risky_clauses_text})
        return response
        
    except Exception as e:
        print(f"An error occurred in get_negotiation_points: {e}")
        return "Sorry, an unexpected error occurred while generating negotiation points."

# --- (Your other functions: get_answer_from_doc, get_summary, get_clause_grading) ---
# --- For consistency, you can keep them as they are, or update them to use the ---
# --- new `analyze_text_with_prompt` function if you prefer. They will work either way. ---
def get_answer_from_doc(pdf_path: str, question: str):
    docs = load_and_split_pdf(pdf_path)
    if not docs:
        return "Sorry, I could not extract any text from the provided PDF."
    try:
        embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
        db = FAISS.from_documents(docs, embeddings)
        relevant_docs = db.similarity_search(question, k=2)
        llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.2)
        chain = load_qa_chain(llm, chain_type="stuff")
        input_data = {"input_documents": relevant_docs, "question": question}
        response = chain(input_data)
        return response.get('output_text', 'Could not find an answer.')
    except Exception as e:
        print(f"An error occurred in get_answer_from_doc: {e}")
        return "Sorry, an unexpected error occurred."


def get_summary(pdf_path: str):
    docs = load_and_split_pdf(pdf_path)
    if not docs:
        return "Sorry, I could not extract any text from the provided PDF."
    prompt = """
    You are an expert legal assistant. Your task is to create a concise, easy-to-read "TL;DR" (Too Long; Didn't Read) summary...
    Here is the document text:
    "{document_text}"
    """
    return analyze_text_with_prompt(docs, prompt, "document_text")


def get_clause_grading(pdf_path: str):
    docs = load_and_split_pdf(pdf_path)
    if not docs:
        return "Sorry, I could not extract any text from the provided PDF."
    prompt = """
    You are a senior legal analyst. Your task is to review the following legal document...
    Here is the document text:
    "{document_text}"
    """
    return analyze_text_with_prompt(docs, prompt, "document_text")

# In backend/doc_analyzer.py, replace the old run_simulation_turn function

def run_simulation_turn(scenario: str, user_role: str, document_context: str, history: list):
    """Handles a single turn in the legal role-play simulation."""
    
    ai_role = "Opposing Counsel"
    if user_role in ["Plaintiff", "Defendant", "Witness"]:
        ai_role = "Judge"
    elif user_role == "Tenant":
        ai_role = "Landlord"
    elif user_role == "Employee":
        ai_role = "HR Manager"

    history_str = "\n".join([f"{msg.get('role', 'unknown')}: {msg.get('content', '')}" for msg in history])

    # THE FIX IS ON THIS LINE: Corrected the typo from 'document_contexthere'
    prompt_template = f"""
    You are an AI role-playing as a {ai_role} in a legal simulation.
    Your personality should be professional, firm, and realistic for your role.

    **SCENARIO:** {scenario}
    **CONTEXT FROM THEIR DOCUMENT:** {document_context} 
    **YOUR ROLE:** {ai_role}
    **THEIR ROLE:** {user_role}

    **ONGOING CONVERSATION:**
    {history_str}

    Based on the context and the conversation so far, provide your next response as the {ai_role}.
    Keep your response concise and focused on moving the simulation forward. Do not break character.
    Your response now:
    """
    
    llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.7)
    response = llm.invoke(prompt_template)
    return response.content


def get_simulation_feedback(conversation_history: str):
    """Acts as a legal coach to provide feedback on the user's performance."""
    
    prompt_template = """
    You are a professional communication coach specializing in legal scenarios.
    Analyze the following conversation transcript from a role-playing simulation. The user played one of the roles.

    Your task is to provide constructive, actionable feedback on the user's performance. Focus on:
    1.  **Clarity of Argument:** Were their points clear and logical?
    2.  **Tone and Professionalism:** Was their language appropriate for the scenario?
    3.  **Potential Improvements:** Suggest specific ways they could have phrased their arguments more effectively.

    Provide the feedback in a structured Markdown format. Do not be overly harsh; the goal is to help them improve.

    **CONVERSATION TRANSCRIPT:**
    {transcript}

    Your detailed feedback now:
    """

    llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.2)
    prompt = PromptTemplate(template=prompt_template, input_variables=["transcript"])
    chain = prompt | llm | StrOutputParser()
    response = chain.invoke({"transcript": conversation_history})
    return response

def get_visual_analysis(pdf_path: str):
    """Analyzes the visual properties of a PDF using a multimodal model."""
    try:
        # Step 1: Convert each PDF page to an image in memory
        doc = fitz.open(pdf_path)
        page_images = []
        for page_num in range(len(doc)):
            page = doc[page_num]
            pix = page.get_pixmap(dpi=150) # Render at 150 DPI
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            page_images.append(img)
        
        if not page_images:
            return "Could not convert PDF to images for visual analysis."

        # Step 2: Create the multimodal prompt
        # The prompt is a list containing text and images
        prompt_parts = [
            "You are a meticulous document auditor. Your task is to visually inspect the following document pages and provide an 'Integrity Report'. Analyze for three specific things:\n",
            "1.  **Signature Completion:** Look at the signature areas, especially on the last page. Are the signature lines filled? Are there dates? State whether the document appears to be 'Signed' or 'Unsigned'.\n",
            "2.  **Formatting Anomalies:** Look for any visual inconsistencies like mismatched fonts in the same paragraph, handwritten notes in the margins, oddly spaced text, or anything that looks like a non-standard or last-minute alteration.\n",
            "3.  **Page Completeness:** Look for any page numbering (e.g., 'Page X of Y'). Based on this, does the document appear to be complete or are pages potentially missing?\n",
            "Provide a concise summary report of your findings in Markdown format.",
        ]
        
        # Add the page images to the prompt list
        prompt_parts.extend(page_images)

        # Step 3: Call the model with the multimodal prompt
        llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash")
        
        # The model automatically understands the mixed list of text and images
        response = llm.invoke(prompt_parts)
        
        return response.content

    except Exception as e:
        print(f"An error occurred in get_visual_analysis: {e}")
        return "Sorry, an unexpected error occurred during the visual analysis."
