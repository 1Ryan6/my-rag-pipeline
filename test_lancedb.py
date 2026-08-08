import os
import shutil

import lancedb
from lancedb.embeddings import get_registry
from lancedb.pydantic import LanceModel, Vector

if os.path.exists("test_lancedb"):
    shutil.rmtree("test_lancedb")

ollama_model = get_registry().get("ollama").create(name="nomic-embed-text")


class Document(LanceModel):
    text: str = ollama_model.SourceField()
    vector: Vector(768) = ollama_model.VectorField()
    filename: str


db = lancedb.connect("test_lancedb")
table = db.create_table("documents", schema=Document, exist_ok=True)

table.add([{"text": "The password is OllamaRocks2026.", "filename": "secret.pdf"}])
table.create_fts_index("text", replace=True)

results = table.search("password", query_type="hybrid").limit(1).to_pydantic(Document)
print("HYBRID RESULT:", results[0].text if results else "NONE")
