from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import chat, rag, calc, evaluation, agent
from app.deps import create_tables
from app.services.rag_service import RAGService
import os
import json
import hashlib
from dotenv import load_dotenv
load_dotenv()

INGESTION_TRACKING_FILE = ".ingested_documents.json"

def get_file_hash(filepath: str) -> str:
    """Calculate MD5 hash of a file to detect changes"""
    with open(filepath, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()

def load_ingested_files() -> dict:
    """Load the record of already ingested files"""
    if os.path.exists(INGESTION_TRACKING_FILE):
        try:
            with open(INGESTION_TRACKING_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_ingested_files(ingested_files: dict):
    """Save the record of ingested files"""
    with open(INGESTION_TRACKING_FILE, "w") as f:
        json.dump(ingested_files, f, indent=2)

def startup_event():
    # Create DB tables on startup
    create_tables()
    
    # Ingest documents from the data directory (only new/modified files)
    data_dir = "data"
    if os.path.exists(data_dir):
        # Load tracking file to see what's already been ingested
        ingested_files = load_ingested_files()
        
        from app.deps import SessionLocal
        db = SessionLocal()
        try:
            rag_service = RAGService(db)
            docs_to_ingest = []
            new_ingested_files = {}
            
            for filename in os.listdir(data_dir):
                if filename.endswith(".txt"):
                    filepath = os.path.join(data_dir, filename)
                    file_hash = get_file_hash(filepath)
                    
                    # Check if this file has been ingested before with the same content
                    if filename in ingested_files and ingested_files[filename] == file_hash:
                        print(f"Skipping '{filename}' - already ingested")
                        new_ingested_files[filename] = file_hash
                        continue
                    
                    # New or modified file - ingest it
                    print(f"Ingesting {'new' if filename not in ingested_files else 'modified'} file: {filename}")
                    with open(filepath, "r", encoding="utf-8") as f:
                        content = f.read()
                        # Extract link from the first line
                        lines = content.splitlines()
                        link_line = next((line for line in lines if line.startswith("Link:")), None)
                        if link_line:
                            link = link_line.replace("Link:", "").strip()
                            # The rest of the content
                            main_content = "\n".join(lines[1:]).strip()
                            docs_to_ingest.append({"link": link, "content": main_content})
                            new_ingested_files[filename] = file_hash
            
            if docs_to_ingest:
                print(f"Ingesting {len(docs_to_ingest)} new/modified documents...")
                rag_service.add_bulk_documents(docs_to_ingest, "documents")
                print("✅ Document ingestion complete.")
                # Save the updated tracking file
                save_ingested_files(new_ingested_files)
            else:
                print("✅ No new documents to ingest - all up to date!")
                # Still save to preserve the tracking file
                save_ingested_files(new_ingested_files if new_ingested_files else ingested_files)
        finally:
            db.close()

app = FastAPI()

# Configure CORS to allow frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "http://localhost:3002",
        "http://127.0.0.1:3002",
    ],  # Frontend URLs
    allow_credentials=True,
    allow_methods=["*"],  # Allow all HTTP methods
    allow_headers=["*"],  # Allow all headers
)

@app.on_event("startup")
async def on_startup():
    startup_event()

app.include_router(chat.router, prefix="", tags=["sessions"])  # No prefix - routes are /sessions
app.include_router(rag.router, prefix="/rag", tags=["rag"])
app.include_router(calc.router, prefix="/calculate", tags=["calculation"])
app.include_router(evaluation.router, prefix="/evaluation", tags=["evaluation"])
app.include_router(agent.router, prefix="/agent", tags=["agent"])

@app.get("/")
def read_root():
    return {"message": "Welcome to the AI Agent API"}


