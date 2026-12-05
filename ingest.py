import os
from dotenv import load_dotenv
from pypdf import PdfReader
from generator.rag_factory import RagFactory

load_dotenv()

DOCUMENTS_DIR = "documents_brut"
PROFILE_PATH  = "generator/profiles/cefedem.yaml"
KB_ID         = "general"


def extract_text(filepath: str) -> str:
    if filepath.lower().endswith(".pdf"):
        reader = PdfReader(filepath)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    with open(filepath, "r") as file:
        return file.read()


def main():
    factory = RagFactory()
    ingestion, _ = factory.build(PROFILE_PATH)

    files = sorted(f for f in os.listdir(DOCUMENTS_DIR) if f.endswith(".pdf") or f.endswith(".txt"))

    for filename in files:
        filepath = os.path.join(DOCUMENTS_DIR, filename)
        print(f"Indexation de {filename}…")
        text = extract_text(filepath)
        ingestion.ingest(text, KB_ID, filename)
        print(f"  ✓ {filename}")

    print(f"\n{len(files)} document(s) indexé(s) dans '{KB_ID}'.")


if __name__ == "__main__":
    main()
