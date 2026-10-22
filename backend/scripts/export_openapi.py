"""Write the API's OpenAPI schema, for the frontend's types (`just api-types`). No server needed."""

import argparse
import json
import os
import sys
from pathlib import Path

# The schema doesn't depend on these; they only satisfy settings when no .env is present.
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://unused@localhost/unused")
os.environ.setdefault("SPARK_API_TOKEN", "x" * 32)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/, for `app`

from app.main import create_app

parser = argparse.ArgumentParser()
parser.add_argument("--out", type=Path, help="write here instead of stdout")
args = parser.parse_args()

schema = json.dumps(create_app().openapi(), indent=1, sort_keys=True) + "\n"
if args.out:
    args.out.write_text(schema, encoding="utf-8")
else:
    print(schema, end="")
