import os
import sys

sys.path.insert(0, os.path.abspath("backend"))

from services.llm import generate_response

context = [
    (
        "This is a transcript. The student took 5 classes: Math, English, Science, History, Art.",
        "transcript.pdf",
    ),
    ("This is a final exam solution for Math 101. The answer is 42.", "exam.pdf"),
]

ans, srcs = generate_response("How many classes have I taken so far?", context)
print("ANSWER:")
print(repr(ans))
print("SOURCES:")
print(srcs)
