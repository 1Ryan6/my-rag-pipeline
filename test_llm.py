import re


def clean_llm_response(raw_text: str) -> str:
    cleaned = re.sub(r"<scratchpad>.*?</scratchpad>", "", raw_text, flags=re.DOTALL)
    cleaned = re.sub(r"<scratchpad>.*$", "", cleaned, flags=re.DOTALL)
    return cleaned.strip()


print(repr(clean_llm_response("<scratchpad> testing </scratchpad>")))
print(repr(clean_llm_response("<scratchpad> testing </scratchpad>\nAnswer.")))
print(repr(clean_llm_response("<scratchpad> testing ")))
