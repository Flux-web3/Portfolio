#!/usr/bin/env python3
"""Validate generated and committed two-page Community Manager / Customer Support PDFs."""
from pathlib import Path
import sys
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
COMMITTED = ROOT / "Olamide_Olanipekun_Community_Management_Resume.pdf"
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
    "OLAMIDE OLANIPEKUN", "WEB3 COMMUNITY MANAGER", "CUSTOMER SUPPORT", "CX", "7+ years",
    "YNX", "Apr 2025", "May 2026", "Product Manager | Growth Lead", "Built and owned the YNX community from scratch",
    "Sourced moderators", "marketing talent", "developers",
    "Deserialise.xyz", "Apr 2024", "May 2025", "Eclipse chain launch", "Asia",
    "$30M+", "40% activation improvement", "wider team",
    "Product Manager", "Sep 2022", "Dec 2023", "Product Manager & Growth Operations Lead",
    "Community & Customer Support Specialist", "May 2022",
    "5,000 members", "six-person Discord and Telegram team",
    "two-person website support team", "5-15-minute response times",
    "Gotabit", "Feb 2021", "Oct 2022",
    "Betboom", "Jan 2020", "Sep 2021", "50,000 members", "5-7 minutes",
    "B.Sc.Ed., Mathematics and Education", "Second Class Upper",
    "Zendesk", "Discord", "Telegram", "weekly reports",
]
EXCLUDED = [
    "flux.fx05@gmail.com", "Lagos, Nigeria", "$39M", "39M+",
    "50% reduction in operational bottlenecks", "community ownership at Deserialise", "University of Lagos", "Product Manager & Growth Lead",
    "CGPA", "Completed 2026", "3.8/5",
]

def inspect(path: Path) -> None:
    if not path.is_file():
        raise SystemExit(f"FAIL: missing PDF: {path}")
    reader = PdfReader(str(path), strict=True)
    if len(reader.pages) != 2:
        raise SystemExit(f"FAIL: {path.name} must be exactly 2 pages; got {len(reader.pages)}")
    parts, links = [], set()
    for i, page in enumerate(reader.pages, start=1):
        width, height = float(page.mediabox.width), float(page.mediabox.height)
        if abs(width - 595.276) > 1 or abs(height - 841.89) > 1:
            raise SystemExit(f"FAIL: page {i} is not A4")
        value = " ".join((page.extract_text() or "").split())
        if not value:
            raise SystemExit(f"FAIL: page {i} has no selectable text")
        if any(ord(ch) < 32 and ch not in "\t\n\r" for ch in value):
            raise SystemExit(f"FAIL: page {i} contains control characters")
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
        parts.append(value)
        for annotation in (page.get("/Annots") or []):
            action = annotation.get_object().get("/A", {})
            if action.get("/URI"):
                links.add(str(action["/URI"]))
    if links != LINKS:
        raise SystemExit(f"FAIL: link audit mismatch; missing={LINKS-links}; unexpected={links-LINKS}")
    if "Community & Customer Support Specialist".casefold() not in parts[1][:700].casefold():
        raise SystemExit("FAIL: page two must begin with the separate Limitless community/customer-support role")
    text = " ".join(parts)
    missing = [x for x in REQUIRED if x.casefold() not in text.casefold()]
    if missing:
        raise SystemExit("FAIL: Community/Customer Support résumé is missing current content: " + "; ".join(missing))
    stale = [x for x in EXCLUDED if x.casefold() in text.casefold()]
    if stale:
        raise SystemExit("FAIL: Community/Customer Support résumé contains stale/private content: " + "; ".join(stale))

inspect(GENERATED)
if not GENERATED_ONLY:
    inspect(COMMITTED)
print("PASS: Community Manager / Customer Support résumé is exactly two A4 pages, ATS-readable, includes the current YNX/Deserialise achievements and both separate Limitless roles, uses $30M+ correctly, and omits personal email/home location.")
