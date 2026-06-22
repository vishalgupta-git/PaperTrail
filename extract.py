import json
import os
from dotenv import load_dotenv
from schema import Receipt

import ollama

load_dotenv()

MODEL = os.getenv("OLLAMA_MODEL","llama3.1")


PROMPT = """You are a precise document data extractor.
Extract the receipt details from the text below.
Only use information present in the text. If a field is missing, leave it null.

RECEIPT TEXT:
{text}
"""


def extract_receipt(text:str)->Receipt:

    response = ollama.chat(
        model = MODEL,
        messages = [{"role":"user",'content':PROMPT.format(text=text)}],
        format=Receipt.model_json_schema(),
        options={'temperature':0},
    )
    data=json.loads(response["message"]['content'])
    return Receipt.model_validate(data)

if __name__ == "__main__":
    import sys
    from ingest import ingest
    text = ingest(sys.argv[1]).text    
    receipt = extract_receipt(text)
    print(receipt.model_dump_json(indent=3))
