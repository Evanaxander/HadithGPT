"""
Run this ONCE after placing your PDFs in backend/data/pdfs/
It rebuilds the vector index and saves it to disk.

Usage:
    cd backend
    python ../scripts/build_index.py
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
from server import build_index, PDF_DIR

print(f"PDF directory : {PDF_DIR.resolve()}")
pdfs = list(PDF_DIR.glob('*.pdf'))
print(f"PDFs found    : {len(pdfs)}")
for p in pdfs:
    print(f"  {p.name}")

build_index()
print("Index built. Start the server now.")
