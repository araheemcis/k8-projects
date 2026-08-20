import os
import fitz  # PyMuPDF
import json
import logging
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import ChatPromptTemplate

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("pdf-agent")

app = FastAPI(title="AI PDF Remediation Agent")

# Initialize Gemini 1.5 Pro
llm = ChatGoogleGenerativeAI(
    model="gemini-1.5-pro", 
    temperature=0, 
    google_api_key=os.getenv("GEMINI_API_KEY")
)

def apply_surgical_edits(input_path: str, output_path: str, changes: dict):
    doc = fitz.open(input_path)
    found_any = False
    for page in doc:
        for original, replacement in changes.items():
            text_instances = page.search_for(original)
            if text_instances:
                found_any = True
                for inst in text_instances:
                    page.add_redaction_item(inst, text=replacement, fill=(1, 1, 1))
                    page.apply_redactions()
                    page.insert_text(inst.tl, replacement, fontsize=10, color=(0, 0, 0))
    doc.save(output_path)
    doc.close()
    return found_any

@app.post("/process-pdf")
async def process_pdf(file: UploadFile = File(...), requirements: str = Form(...)):
    in_file = f"/tmp/input_{file.filename}"
    out_file = f"/tmp/output_{file.filename}"
    try:
        content = await file.read()
        with open(in_file, "wb") as f:
            f.write(content)
        
        with fitz.open(in_file) as doc:
            full_text = "".join([page.get_text() for page in doc])
        
        prompt = ChatPromptTemplate.from_template("""
        Return ONLY valid JSON mapping "old_text": "new_text".
        Content: {content}
        Task: {requirements}
        """)
        
        chain = prompt | llm
        ai_response = chain.invoke({"content": full_text[:10000], "requirements": requirements})
        
        # Robust cleaning to avoid VI truncation issues
        raw_output = ai_response.content.strip()
        for tag in ["```json", "
```"]: raw_output = raw_output.replace(tag, "")
        clean_json = raw_output.strip()
        
        try:
            change_map = json.loads(clean_json)
        except json.JSONDecodeError:
            logger.error(f"JSON Fail: {raw_output}")
            raise HTTPException(status_code=500, detail="Invalid AI JSON")

        apply_surgical_edits(in_file, out_file, change_map)
        return FileResponse(path=out_file, filename=f"Fixed_{file.filename}")

    except Exception as e:
        logger.error(f"Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(in_file): os.remove(in_file)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
