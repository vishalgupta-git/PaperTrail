import argparse
import json
from pathlib import Path

from datasets import load_dataset
from dotenv import load_dotenv

load_dotenv()

data_link = "naver-clova-ix/cord-v2"
SAMPLE_DIR = Path(__file__).resolve().parent / "samples" / "cord"

def load(split :str = "test"):
    return load_dataset(data_link,split=split)


def ground_truth(example) -> dict:
    return json.loads(example['ground_truth']).get("gt_parse",{})



def export(n:int,split:str="test")-> None:
    SAMPLE_DIR.mkdir(parents=True,exist_ok=True)
    ds = load(split)
    for i in range(min((n),len(ds))):
        ex = ds[i]
        
        # save the images 
        ex['image'].save(SAMPLE_DIR/f"{split}_{i}.png")

        # save the text
        (SAMPLE_DIR / f"{split}_{i}.gt.json").write_text(

            json.dumps(ground_truth(ex),indent=4)
        )

    print(f"Exported {min(n, len(ds))} samples to {SAMPLE_DIR}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-e","--export",type=int,default=3,help="export N samples")
    args = parser.parse_args()

    if args.export <= 0:
        parser.error("--export must be a positive number of samples")
    export(args.export)
