from fastapi import FastAPI, UploadFile, File, Form
from odin.generator.rag_factory import RagFactory
from odin.ingestion.orchestrator import IngestionOrchestrator
from odin.interrogation.orchestrator import QueryOrchestrator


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
            content = await file.read()
            self.ingestion.ingest(content.decode("utf-8"), kb_id)
            return {"status": "indexed", "kb_id": kb_id}

        @self.app.post("/upload")
        async def upload(file: UploadFile = File(...), user_id: str = Form(...)):
            self.factory.get_or_create_personal_kb(user_id)
            content = await file.read()
            self.ingestion.ingest(content.decode("utf-8"), f"perso_{user_id}")
            return {"status": "indexed", "kb_id": f"perso_{user_id}"}

        @self.app.post("/ask")
        async def ask(question: str = Form(...), user_id: str = Form("default")):
            response = self.query.ask(question, user_id)
            return {"response": response}
