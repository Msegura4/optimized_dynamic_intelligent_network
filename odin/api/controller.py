import io
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pypdf import PdfReader
from odin.generator.rag_factory import RagFactory
from odin.ingestion.orchestrator import IngestionOrchestrator
from odin.interrogation.orchestrator import QueryOrchestrator


def extract_text(filename: str, raw_bytes: bytes) -> str:
    if filename.lower().endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    return raw_bytes.decode("utf-8")


class ApiController:
    def __init__(self, factory: RagFactory, ingestion: IngestionOrchestrator, query: QueryOrchestrator):
        self.factory = factory
        self.ingestion = ingestion
        self.query = query
        self.app = FastAPI()
        self._register_routes()

    def _register_routes(self):
        @self.app.post("/ingest")
        async def ingest(file: UploadFile = File(...), kb_id: str = Form("general")):
            raw = await file.read()
            text = extract_text(file.filename, raw)
            self.ingestion.ingest(text, kb_id, file.filename)
            return {"status": "indexed", "kb_id": kb_id}

        @self.app.post("/upload")
        async def upload(file: UploadFile = File(...), user_id: str = Form(...)):
            self.factory.get_or_create_personal_kb(user_id)
            raw = await file.read()
            text = extract_text(file.filename, raw)
            self.ingestion.ingest(text, f"perso_{user_id}", file.filename)
            return {"status": "indexed", "kb_id": f"perso_{user_id}"}

        @self.app.post("/ask")
        async def ask(question: str = Form(...), user_id: str = Form("default")):
            response = self.query.ask(question, user_id)
            return {"response": response}

        @self.app.get("/")
        async def serve_index():
            return FileResponse("frontend/index.html")

        self.app.mount("/css", StaticFiles(directory="frontend/css"), name="css")
        self.app.mount("/js",  StaticFiles(directory="frontend/js"),  name="js")
