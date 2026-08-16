import os
import sys

sys.path.insert(0, os.path.abspath("backend"))
from services.llm import generate_response
from services.vector_db import search_documents

context = search_documents("How many classes have I taken so far?", 5)
ans, srcs = generate_response("How many classes have I taken so far?", context)
print("ANSWER:")
print(repr(ans))
