import io
import os

import httpx
import ollama
from dotenv import load_dotenv
from PIL import Image, UnidentifiedImageError
from pydantic import ValidationError

from schema import Receipt

load_dotenv()

PROMPT = """You are a precise receipt data extractor. Read the receipt in the image and extract its details.

Rules:
- The image is the only source of truth. Extract only what is visibly printed — do not guess, infer, or compute any value.
- If a field is not present on the receipt, leave it null. Do not invent fields or values to fill the schema.
- Copy numbers exactly as printed, digit for digit. Do not round, reformat, or recalculate. Never derive the total by adding items yourself — only read the total that is actually printed.
- Transcribe the merchant name exactly as shown, in its original language and script. Do not translate or romanize it.
- Each line item is one entry even if its name wraps across multiple lines — join the wrapped parts into a single name; do not split one item into two.
- Keep line items in the order they appear on the receipt.
"""


class ExtractionError(Exception):
    """The VLM call failed or returned output that doesn't fit the schema."""


_client: ollama.Client | None = None


def _get_client() -> ollama.Client:
    global _client
    if _client is None:
        _client = ollama.Client(
            host=os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434"),
            timeout=float(os.getenv("EXTRACT_TIMEOUT", "180")),
        )
    return _client


def downscale_img(path: str, side: int = 1280) -> bytes:
    try:
        im = Image.open(path).convert("RGB")
    except (UnidentifiedImageError, OSError) as e:
        raise ValueError(f"Not a readable image: {path}") from e
    im.thumbnail((side, side))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def extract(file_path: str) -> Receipt:
    image = downscale_img(file_path)
    client = _get_client()
    try:
        response = client.chat(
            model=os.getenv("OLLAMA_VLM_MODEL", "qwen2.5vl:7b"),
            messages=[{"role": "user", "content": PROMPT, "images": [image]}],
            format=Receipt.model_json_schema(),
            options={"temperature": 0},
            keep_alive="5m",
        )
    except (httpx.HTTPError, ollama.ResponseError) as e:
        raise ExtractionError(f"Ollama request failed: {e}") from e

    try:
        return Receipt.model_validate_json(response["message"]["content"])
    except ValidationError as e:
        raise ExtractionError(f"Model output did not match the Receipt schema: {e}") from e


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Extract Receipt")
    parser.add_argument("file_path", help="Path to the receipt image")
    args = parser.parse_args()
    print(extract(args.file_path).model_dump_json(indent=2))
