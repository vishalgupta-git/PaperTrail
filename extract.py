import json
import os
from dotenv import load_dotenv
from schema import Receipt
import ollama

load_dotenv()

def downscale_img(path, side=1280):
    from PIL import Image; import io
    im = Image.open(path).convert("RGB"); im.thumbnail((side, side))
    b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()


def _extract_vlm(file_path:str )-> Receipt:

    PROMPT = """You are a precise receipt data extractor. Read the receipt in the image and extract its details.

  Rules:
  - The image is the only source of truth. Extract only what is visibly printed — do not guess, infer, or compute any value.
  - If a field is not present on the receipt, leave it null. Do not invent fields or values to fill the schema.
  - Copy numbers exactly as printed, digit for digit. Do not round, reformat, or recalculate. Never derive the total by adding items yourself — only read the total that is actually printed.
  - Transcribe the merchant name exactly as shown, in its original language and script. Do not translate or romanize it.
  - Each line item is one entry even if its name wraps across multiple lines — join the wrapped parts into a single name; do not split one item into two.
  - Keep line items in the order they appear on the receipt.
  """


    response = ollama.chat(
        model=os.getenv('OLLAMA_VLM_MODEL','qwen2.5vl:7b'),
        messages=[{
            'role':'user',
            'content': PROMPT,
            'images' :[file_path],}],
        format= Receipt.model_json_schema(),
    options={'temperature': 0, 'keep_alive': '5m'})

    receipt =Receipt.model_validate_json(response['message']['content'])
    return receipt


def _extract_vlm_host(file_path:str )-> Receipt|None:
    print('Client ')
    from ollama import Client

    PROMPT = """You are a precise receipt data extractor. Read the receipt in the image and extract its details.

  Rules:
  - The image is the only source of truth. Extract only what is visibly printed — do not guess, infer, or compute any value.
  - If a field is not present on the receipt, leave it null. Do not invent fields or values to fill the schema.
  - Copy numbers exactly as printed, digit for digit. Do not round, reformat, or recalculate. Never derive the total by adding items yourself — only read the total that is actually printed.
  - Transcribe the merchant name exactly as shown, in its original language and script. Do not translate or romanize it.
  - Each line item is one entry even if its name wraps across multiple lines — join the wrapped parts into a single name; do not split one item into two.
  - Keep line items in the order they appear on the receipt.
  """
    receipt = None
    file=downscale_img(file_path)
    try:
        client = Client(host=os.getenv('OLLAMA_HOST','localhost:11434'))
        response = client.chat(
        model=os.getenv('OLLAMA_VLM_MODEL','qwen2.5vl:7b'),
        messages=[{
            'role':'user',
            'content': PROMPT,
            'images' :[file],}],
        format= Receipt.model_json_schema(),
    options={'temperature': 0},
    keep_alive= '5m')
        receipt =Receipt.model_validate_json(response['message']['content'])

    except ConnectionError:
        print('Error Connection ')

    return receipt



def extract(file_path : str ,host:bool=False)-> Receipt|None:
    if host:
        return _extract_vlm_host(file_path)
    else:
        return _extract_vlm(file_path)


if __name__ == "__main__":
    import sys
    import argparse
    parser = argparse.ArgumentParser(description='Extract Receipt')
    parser.add_argument('file_path',help='Path to the receipt image')
    parser.add_argument(
        '--host',
        action='store_true',
        help='Use the networked ollama model',
    )
    args = parser.parse_args()
    receipt = extract(args.file_path,host=args.host)
    if receipt:

        print(receipt.model_dump_json(indent=2))
