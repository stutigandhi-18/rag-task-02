import sys, json, hashlib
from pathlib import Path
from collections import Counter
from pypdf import PdfReader


DATA = Path(sys.argv[1] if len(sys.argv) > 1 else "../ncert-biology")
META = Path(sys.argv[2] if len(sys.argv) > 2 else "../RAGUnderPressure/data")

docs = json.loads((META / "manifest.json").read_text(encoding="utf-8"))["documents"]
lines = (META / "pages.jsonl").read_text(encoding="utf-8").splitlines()
pages = [json.loads(line) for line in lines if line.strip()]

pdfs, counted, problems = Counter(), Counter(), []
expected = set()

for d in docs:
    path = DATA / d["relative_path"].replace("NCERT_RAG_DATA/", "")
    want = d["physical_page_count"]
    for n in range(1, want + 1):
        expected.add((d["document_id"], n))

    if not path.exists():
        problems.append(f"Missing PDF: {path.name}")
        continue

    got = len(PdfReader(path).pages)
    pdfs[d["class"]] += 1
    counted[d["class"]] += got
    if got != want:
        problems.append(f"{path.name}: {got} pages, expected {want}")
    if hashlib.sha256(path.read_bytes()).hexdigest() != d["sha256"]:
        problems.append(f"{path.name}: fingerprint differs")

ids = Counter(p["page_id"] for p in pages)
listed = Counter((p["document_id"], p["physical_page_number"]) for p in pages)

problems += [f"Duplicate Page ID: {i}" for i, c in ids.items() if c > 1]
problems += [f"Page listed twice: {k}" for k, c in listed.items() if c > 1]
problems += [f"Page not in list: {k}" for k in sorted(expected - set(listed))]
problems += [f"Extra page in list: {k}" for k in sorted(set(listed) - expected)]

for cls in (11, 12):
    print(f"Class {cls}: {pdfs[cls]} PDFs, {counted[cls]} pages")
print(f"Total: {sum(pdfs.values())} PDFs, {sum(counted.values())} pages")
print("Unique Page IDs:", len(ids))
print("Problems:", len(problems))
for p in problems:
    print(" -", p)