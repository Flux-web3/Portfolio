#!/usr/bin/env python3
"""Validate generated and committed two-page Product Manager résumé PDFs."""
from pathlib import Path
import sys
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
COMMITTED = ROOT / "Olamide-Olanipekun-Product-Manager.pdf"
args = [a for a in sys.argv[1:] if a != "--generated-only"]
GENERATED = Path(args[0]) if args else COMMITTED
GENERATED_ONLY = "--generated-only" in sys.argv[1:]
LINKS = {
    "https://www.linkedin.com/in/olanipekun-olamide-flux-939a34235/",
    "https://olamide-olanipekun.vercel.app/#/",
    "https://github.com/Flux-web3",
    "https://t.me/king_flux",
}
REQUIRED = [
    "OLAMIDE OLANIPEKUN", "TECHNICAL PRODUCT MANAGER",
    "4+ years of hands-on product and project management", "7+ years", "$30M+", "40%", "30%",
    "YNX", "Apr 2025", "May 2026", "Product Manager | Growth Lead",
    "Dextopus", "Aug 2025", "Feb 2026",
    "Deserialise.xyz", "Apr 2024", "May 2025", "Eclipse chain launch", "Asia",
    "largest user region", "activation improvement",
    "Debonk Bot", "eight-person team",
    "Limitless Prop Firm", "May 2022", "Sep 2022", "Dec 2023", "Product Manager & Growth Operations Lead title began Sep 2022", "5,000 members",
    "six-person community team", "two-person website-support team",
    "Betboom", "Jan 2020", "Sep 2021", "50,000 members",
    "FortaFlow", "SYNODOS", "SPATIUM", "Capstone",
    "no live order execution", "synthetic markets", "market-data rights",
    "B.Sc. (Ed.), Mathematics and Education", "Second Class Upper",
]
EXCLUDED = [
    "flux.fx05@gmail.com", "Lagos, Nigeria", "$39M", "39M+",
    "Build is paused", "build paused", "coding/build work is currently paused",
    "Community & Customer Support Specialist", "University of Lagos", "Dextopus | Web3 product", "Product Manager & Growth Lead", "CGPA", "50% reduction",
]

def inspect(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"FAIL: missing PDF: {path}")
    reader = PdfReader(str(path), strict=True)
    if len(reader.pages) != 2:
        raise SystemExit(f"FAIL: {path.name} must be exactly 2 pages; got {len(reader.pages)}")
    texts, links = [], set()
    for i, page in enumerate(reader.pages, start=1):
        width, height = float(page.mediabox.width), float(page.mediabox.height)
        if abs(width - 595.276) > 1 or abs(height - 841.89) > 1:
            raise SystemExit(f"FAIL: {path.name} page {i} is not A4")
        value = " ".join((page.extract_text() or "").split())
        if not value:
            raise SystemExit(f"FAIL: page {i} has no selectable text")
        samples = []
        def collect(text, cm, tm, font_dict, font_size):
            if text.strip():
                try: samples.append((float(font_size), len(text.strip())))
                except (TypeError, ValueError): pass
        page.extract_text(visitor_text=collect)
        total = sum(n for _, n in samples)
        readable = sum(n for size, n in samples if size >= 10.0)
        if not total or readable / total < 0.65:
            raise SystemExit(f"FAIL: page {i} principal type is below the 10 pt readability threshold")
        if any(ord(ch) < 32 and ch not in "\t\n\r" for ch in value):
            raise SystemExit(f"FAIL: page {i} contains control characters")
        texts.append(value)
        for annotation in (page.get("/Annots") or []):
            action = annotation.get_object().get("/A", {})
            if action.get("/URI"):
                links.add(str(action["/URI"]))
    if links != LINKS:
        raise SystemExit(f"FAIL: link audit mismatch; missing={LINKS-links}; unexpected={links-LINKS}")
    text = " ".join(texts)
    missing = [x for x in REQUIRED if x.casefold() not in text.casefold()]
    if missing:
        raise SystemExit("FAIL: PM résumé is missing current content: " + "; ".join(missing))
    stale = [x for x in EXCLUDED if x.casefold() in text.casefold()]
    if stale:
        raise SystemExit("FAIL: PM résumé contains stale/private content: " + "; ".join(stale))
    page2 = texts[1].casefold()
    if "product manager | team lead" not in page2[:600] or "debonk bot" not in page2[:600]:
        raise SystemExit("FAIL: page two should begin with the Debonk experience continuation")
    if text.casefold().count("deserialise.xyz") != 1:
        raise SystemExit("FAIL: Deserialise experience must appear once")
    return text

checks = (("generated", GENERATED),) if GENERATED_ONLY else (("committed", COMMITTED), ("generated", GENERATED))
for label, path in checks:
    inspect(path)
    if not GENERATED_ONLY and label == "generated" and COMMITTED.resolve() != GENERATED.resolve():
        if COMMITTED.read_bytes() != GENERATED.read_bytes():
            raise SystemExit("FAIL: committed PM PDF differs from canonical generated output")
print("PASS: Product Manager résumé is exactly two A4 pages, ATS-readable, includes the updated role history and product portfolio, uses the correct $30M+ Deserialise figure, and omits personal email/home location.")
