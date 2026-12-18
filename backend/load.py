"""Loads tenders from a JSON file into the database: python load.py [file]"""
import sys
from pathlib import Path

from pydantic import TypeAdapter

import db
from models import Tender


def load(path):
    tenders = TypeAdapter(list[Tender]).validate_json(Path(path).read_bytes())
    return db.save_tenders([t.model_dump() for t in tenders])


if __name__ == "__main__":
    file = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "data" / "tenders.json"
    print(f"{load(file)} tenders loaded")
