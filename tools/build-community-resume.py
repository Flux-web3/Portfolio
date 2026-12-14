#!/usr/bin/env python3
"""Build the two-page Community Manager and Customer Support résumé, refreshed 2026-12-14."""
from __future__ import annotations
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, HRFlowable, PageBreak

rl_config.invariant = 1
ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "Olamide_Olanipekun_Community_Management_Resume.pdf"
OUT.parent.mkdir(parents=True, exist_ok=True)

INK = colors.HexColor("#20272B")
ACCENT = colors.HexColor("#A96512")
BODY = colors.HexColor("#343D42")
MUTED = colors.HexColor("#5D6870")
LINE = colors.HexColor("#D9DFE2")
WASH = colors.HexColor("#FBF4E8")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="Name", fontName="Helvetica-Bold", fontSize=24, leading=27, textColor=INK, spaceAfter=3))
styles.add(ParagraphStyle(name="Headline", fontName="Helvetica-Bold", fontSize=11.2, leading=14, textColor=ACCENT, spaceAfter=4))
styles.add(ParagraphStyle(name="Contact", fontName="Helvetica", fontSize=9.2, leading=11.8, textColor=MUTED, spaceAfter=5))
styles.add(ParagraphStyle(name="Section", fontName="Helvetica-Bold", fontSize=11.0, leading=13.2, textColor=ACCENT, spaceBefore=4.5, spaceAfter=2.0, keepWithNext=True))
styles.add(ParagraphStyle(name="Summary", fontName="Helvetica", fontSize=11.0, leading=14.4, textColor=BODY, spaceAfter=3))
styles.add(ParagraphStyle(name="Role", fontName="Helvetica-Bold", fontSize=10.7, leading=13.2, textColor=INK))
styles.add(ParagraphStyle(name="Date", fontName="Helvetica", fontSize=9.0, leading=10.8, textColor=MUTED, alignment=TA_RIGHT))
styles.add(ParagraphStyle(name="RoleText", fontName="Helvetica", fontSize=10.7, leading=14.0, textColor=BODY, spaceAfter=2))
styles.add(ParagraphStyle(name="ResumeBullet", fontName="Helvetica", fontSize=10.7, leading=13.9, textColor=BODY, leftIndent=9, firstLineIndent=-6, spaceAfter=1.0))
styles.add(ParagraphStyle(name="SkillTitle", fontName="Helvetica-Bold", fontSize=10.0, leading=12.0, textColor=INK, spaceAfter=1))
styles.add(ParagraphStyle(name="SkillText", fontName="Helvetica", fontSize=10.6, leading=13.6, textColor=BODY))
styles.add(ParagraphStyle(name="Small", fontName="Helvetica", fontSize=10.6, leading=13.6, textColor=BODY, spaceAfter=2))

def p(text: str, style: str = "Small") -> Paragraph:
    return Paragraph(text, styles[style])

def section(title: str):
    return [Paragraph(title.upper(), styles["Section"]), HRFlowable(width="100%", thickness=0.6, color=LINE, spaceAfter=3)]

def bullet(text: str):
    return Paragraph("- " + text, styles["ResumeBullet"])

def role(title: str, org: str, dates: str, summary: str, items: list[str]):
    heading = Table([[
        Paragraph(f"{escape(title)} · {escape(org)}", styles["Role"]),
        Paragraph(escape(dates), styles["Date"])
    ]], colWidths=[136 * mm, 48 * mm])
    heading.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))
    # Keep role context intact. For roles without a summary, keep the first
    # responsibility with the heading so neither is stranded at a page edge.
    lead = [heading]
    if summary:
        lead.append(p(summary, "RoleText"))
    elif items:
        lead.append(bullet(items[0]))
        items = items[1:]
    block = [KeepTogether(lead)]
    block.extend(bullet(item) for item in items)
    block.append(Spacer(1, 1.5))
    return block

def footer(canvas, doc):
    canvas.saveState()
    width, height = A4
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(15 * mm, 11 * mm, width - 15 * mm, 11 * mm)
    canvas.setFont("Helvetica", 6.8)
    canvas.setFillColor(MUTED)
    canvas.drawString(15 * mm, 7 * mm, "OLAMIDE OLANIPEKUN  |  COMMUNITY MANAGEMENT")
    canvas.drawRightString(width - 15 * mm, 7 * mm, f"PAGE {doc.page} OF 2")
    if doc.page == 2:
        canvas.setFont("Helvetica-Bold", 7.2)
        canvas.setFillColor(INK)
        canvas.drawString(15 * mm, height - 9 * mm, "OLAMIDE OLANIPEKUN  |  COMMUNITY MANAGEMENT RÉSUMÉ")
        canvas.setStrokeColor(LINE)
        canvas.line(15 * mm, height - 11 * mm, width - 15 * mm, height - 11 * mm)
    canvas.restoreState()

doc = SimpleDocTemplate(
    str(OUT), pagesize=A4, leftMargin=13 * mm, rightMargin=13 * mm,
    topMargin=14 * mm, bottomMargin=14 * mm,
    title="Olamide Olanipekun - Community Management Resume",
    author="Olamide Olanipekun",
    subject="Web3 Community Management, Growth, Customer Support and Operations",
)
story = []

story.append(p("OLAMIDE OLANIPEKUN", "Name"))
story.append(p("WEB3 COMMUNITY MANAGER  |  CUSTOMER SUPPORT &amp; CX  |  GROWTH &amp; OPERATIONS", "Headline"))
story.append(p(
    '<link href="https://www.linkedin.com/in/olanipekun-olamide-flux-939a34235/" color="#A96512">LinkedIn</link>  |  '
    '<link href="https://olamide-olanipekun.vercel.app/#/" color="#A96512">Portfolio</link>  |  '
    '<link href="https://github.com/Flux-web3" color="#A96512">GitHub</link>  |  '
    '<link href="https://t.me/king_flux" color="#A96512">Telegram</link>', "Contact"))

story.extend(section("Professional Summary"))
story.append(p(
    "Web3 community and customer-experience operator with <b>7+ years</b> across community, support, growth and operations. "
    "Builds and moderates Discord/Telegram communities, leads community and support teams, runs Zendesk workflows, and turns "
    "member feedback into service improvements. Supported audiences of <b>50,000</b> and <b>5,000+</b> members, with "
    "<b>5-7-minute</b> and <b>5-15-minute</b> response ranges.", "Summary"))

metrics = Table([[
    p("<b>~50K</b><br/><font color='#5D6870'>Betboom community audience</font>"),
    p("<b>5K+</b><br/><font color='#5D6870'>Limitless members</font>"),
    p("<b>6 + 2</b><br/><font color='#5D6870'>community and support teams</font>"),
    p("<b>5-15 min</b><br/><font color='#5D6870'>Limitless support responses</font>")
]], colWidths=[45*mm,45*mm,45*mm,45*mm])
metrics.setStyle(TableStyle([
    ("BACKGROUND",(0,0),(-1,-1),WASH),("BOX",(0,0),(-1,-1),0.45,LINE),
    ("INNERGRID",(0,0),(-1,-1),0.35,LINE),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
    ("ALIGN",(0,0),(-1,-1),"CENTER"),("LEFTPADDING",(0,0),(-1,-1),5),
    ("RIGHTPADDING",(0,0),(-1,-1),5),("TOPPADDING",(0,0),(-1,-1),5),
    ("BOTTOMPADDING",(0,0),(-1,-1),5)
]))
story.append(metrics)

story.extend(section("Core Skills"))
skills = [
    ("Community Management", "Community strategy and growth; Discord and Telegram; member onboarding; moderation and member conduct; moderator sourcing and coordination; engagement campaigns, AMAs and events; retention and feedback loops."),
    ("Customer Support &amp; CX", "Zendesk ticketing; support triage and escalation; response-time management; support team leadership; customer communications; SOPs, documentation and issue resolution."),
    ("Growth &amp; Go-to-Market", "Campaign coordination; product messaging; ecosystem engagement; launch positioning; Asia-focused user acquisition; partnerships and KOL/influencer coordination."),
    ("Operations &amp; Reporting", "Community analytics; weekly reporting; stakeholder communication; process improvement; bot configuration; automation; cross-functional coordination.")
]
rows=[]
for i in range(0,len(skills),2):
    left=skills[i]; right=skills[i+1]
    rows.append([[p(left[0],"SkillTitle"),p(left[1],"SkillText")],
                 [p(right[0],"SkillTitle"),p(right[1],"SkillText")]])
skill_table=Table(rows,colWidths=[92*mm,92*mm],hAlign="LEFT")
skill_table.setStyle(TableStyle([
    ("VALIGN",(0,0),(-1,-1),"TOP"),("BACKGROUND",(0,0),(-1,-1),WASH),
    ("BOX",(0,0),(-1,-1),0.45,LINE),("INNERGRID",(0,0),(-1,-1),0.35,LINE),
    ("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6),
    ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)
]))
story.append(skill_table)

story.extend(section("Professional Experience"))
story.extend(role("Product Manager & Growth Lead", "YNX", "Apr 2025 - May 2026",
    "Led product development and growth from discovery through launch. Built and owned the YNX community from scratch.",
    [
        "Built and owned the community from the ground up, shaping member engagement and feedback loops alongside product and growth work.",
        "Sourced moderators to support community operations, and sourced marketing talent and developers for growth initiatives and product delivery.",
        "Worked with founders and cross-functional contributors on product direction, launch readiness and operational priorities."
    ]))
story.extend(role("Product Manager & Growth Operations Lead", "Deserialise.xyz", "Apr 2024 - May 2025",
    "Supported product and ecosystem operations for a best-price Web3 swap aggregator. Initial go-to-market focused on Asia, which became the product's largest user region.",
    [
        "Supported go-to-market positioning around the <b>Eclipse chain launch</b> and early ecosystem engagement, targeting Asian users.",
        "The wider team processed <b>$30M+ in platform volume in roughly six months</b>; this is a team outcome, not an individual attribution.",
        "Contributed to a reported <b>40% activation improvement</b> through onboarding and engagement work, and used user feedback to inform product improvements."
    ]))
story.extend(role("Product Manager & Growth Operations Lead", "Limitless Prop Firm", "Sep 2022 - Dec 2023",
    "Led growth-focused product and operational initiatives alongside the separate, concurrent community and customer-support role.",
    []))

story.append(PageBreak())

story.extend(section("Professional Experience (Continued)"))
story.extend(role("Community & Customer Support Specialist", "Limitless Prop Firm", "May 2022 - Dec 2023",
    "Owned day-to-day community operations and customer-support workflows alongside the concurrent product and growth role.",
    [
        "Built and managed Discord and Telegram communities from scratch, growing the community beyond <b>5,000 members</b> through onboarding, moderation, announcements and engagement campaigns.",
        "Led a <b>six-person Discord and Telegram team</b>, coordinating responsibilities, moderation standards and member engagement.",
        "Coordinated a separate <b>two-person website support team</b> and introduced Zendesk ticketing, triage and escalation workflows, maintaining approximately <b>5-15-minute response times</b>.",
        "Configured Discord moderation, security, ticketing and alert bots, and tailored Telegram automation; surfaced recurring user feedback and support issues to product and operations stakeholders."
    ]))
story.extend(role("Community Manager", "Gotabit", "Feb 2021 - Oct 2022",
    "Managed community operations, customer support, content coordination and engagement, acting as a communication link between users and the technical team.",
    [
        "Managed community communications and social content, keeping members informed about project updates and activities.",
        "Handled community enquiries and customer support, coordinating technical issues with the technical team.",
        "Programmed and configured community bots to automate workflows; welcomed users, hosted AMAs and events, and enforced community guidelines.",
        "Prepared weekly reports covering activity, engagement, user feedback and outstanding issues."
    ]))
story.extend(role("Community Management & Growth Contributor", "Betboom", "Jan 2020 - Sep 2021",
    "Built Discord and Telegram communities from scratch and supported ongoing management for an audience of approximately <b>50,000 members</b>.",
    [
        "Managed onboarding, member communications, project updates and engagement campaigns across community channels.",
        "Handled member support with typical response times of approximately <b>5-7 minutes</b> and surfaced recurring issues and feedback to stakeholders."
    ]))

story.extend(section("Additional Web3 Projects"))
story.append(p("Dorum  |  SolFutureNFT  |  ChainPeak Global  |  Debonk"))
story.extend(section("Tools"))
story.append(p("<b>Community &amp; support:</b> Zendesk, Discord, Telegram, Discord moderation/security/ticketing bots and Telegram automation."))
story.append(p("<b>Social &amp; content:</b> X/Twitter, LinkedIn, Buffer and Canva."))
story.append(p("<b>AI &amp; productivity:</b> Claude, ChatGPT and Notion."))
story.append(p("<b>Team collaboration:</b> Trello, Slack and Google Workspace."))
story.extend(section("Education"))
story.append(p("<b>B.Sc.Ed., Mathematics and Education</b> | University of Lagos | <b>Second Class Upper</b>"))

doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(f"Wrote {OUT}")
