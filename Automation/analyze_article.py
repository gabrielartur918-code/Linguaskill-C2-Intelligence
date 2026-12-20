import sqlite3
import re
import json
import requests
from pathlib import Path

DB_PATH = Path("Database/knowledge.db")
OUTPUT = Path("Research Vault") / "Analysis"
OUTPUT.mkdir(parents=True, exist_ok=True)

db = sqlite3.connect(DB_PATH)

text = db.commit()
db.close()

print("\nANALYSIS SAVED.")
print(output_file)
