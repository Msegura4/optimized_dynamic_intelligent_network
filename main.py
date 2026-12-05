import uvicorn
from dotenv import load_dotenv
from generator.rag_factory import RagFactory
from api.controller import ApiController

load_dotenv()


def main():
    factory = RagFactory()
    ingestion, query = factory.build("generator/profiles/cefedem.yaml")
    controller = ApiController(factory=factory, ingestion=ingestion, query=query)
    uvicorn.run(controller.app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
