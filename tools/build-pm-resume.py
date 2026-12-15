#!/usr/bin/env python3
"""Build Olamide Olanipekun's current two-page Product Manager résumé.

Source of truth: the refined Product Manager résumé uploaded 2026-12-11,
reconciled with current product statuses and the owner's 2026-12-14 confirmation
that Deserialise.xyz processed $30M+ in team volume in roughly six months.

Run: python tools/build-pm-resume.py [output.pdf]
Requires: Python 3 and ReportLab.
"""
from __future__ import annotations

import sys
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    KeepTogether, HRFlowable
)

rl_config.invariant = 1

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "Olamide-Olanipekun-Product-Manager.pdf"
OUT.parent.mkdir(parents=True, exist_ok=True)

# ReportLab's built-in Base-14 fonts keep the generated PDF compact and
# reliably searchable/selectable without external font downloads.
pdfmetrics.registerFontFamily("Helvetica", normal="Helvetica", bold="Helvetica-Bold",
                              italic="Helvetica-Oblique", boldItalic="Helvetica-BoldOblique")

NAVY = colors.HexColor("#132B43")
BLUE = colors.HexColor("#1876B9")
BODY = colors.HexColor("#35424E")
MUTED = colors.HexColor("#667482")
LINE = colors.HexColor("#D8E0E7")
PALE = colors.HexColor("#F2F6F9")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="Name", fontName="Helvetica-Bold", fontSize=24, leading=27,
                          textColor=NAVY, spaceAfter=2, alignment=TA_LEFT))
styles.add(ParagraphStyle(name="Headline", fontName="Helvetica-Bold", fontSize=11.3, leading=14.2,
                          textColor=BLUE, spaceAfter=4))
styles.add(ParagraphStyle(name="Contact", fontName="Helvetica", fontSize=9.2, leading=11.8,
                          textColor=MUTED, spaceAfter=4))
styles.add(ParagraphStyle(name="Section", fontName="Helvetica-Bold", fontSize=11.2, leading=13.2,
                          textColor=NAVY, spaceBefore=5, spaceAfter=2.5, keepWithNext=True))
styles.add(ParagraphStyle(name="Summary", fontName="Helvetica", fontSize=11.0, leading=14.5,
                          textColor=BODY, spaceAfter=4))
styles.add(ParagraphStyle(name="BodySmall", fontName="Helvetica", fontSize=10.7, leading=14.0,
                          textColor=BODY, spaceAfter=2))
styles.add(ParagraphStyle(name="Role", fontName="Helvetica-Bold", fontSize=10.7, leading=13.0,
                          textColor=NAVY))
styles.add(ParagraphStyle(name="RoleMeta", fontName="Helvetica", fontSize=9.0, leading=11.2,
                          textColor=MUTED, spaceAfter=2))
styles.add(ParagraphStyle(name="ResumeBullet", fontName="Helvetica", fontSize=10.6, leading=13.8,
                          textColor=BODY, leftIndent=9, firstLineIndent=-6,
                          bulletIndent=0, spaceAfter=0.8))
styles.add(ParagraphStyle(name="Skill", fontName="Helvetica", fontSize=10.6, leading=13.8,
                          textColor=BODY, spaceAfter=2))
styles.add(ParagraphStyle(name="ProjectTitle", fontName="Helvetica-Bold", fontSize=10.7, leading=13.2,
                          textColor=NAVY, spaceAfter=1))


def P(text: str, style: str = "BodySmall") -> Paragraph:
    return Paragraph(text, styles[style])


def section(title: str):
    return [
        Paragraph(title.upper(), styles["Section"]),
        HRFlowable(width="100%", thickness=0.7, color=LINE, spaceAfter=4)
    ]


def bullet(text: str) -> Paragraph:
    return Paragraph("- " + text, styles["ResumeBullet"])


def role(title, company, dates, location, summary, bullets, keep_all=False):
    # Keep title, employer, and dates in one text object so text extraction and
    # ATS parsers encounter them in the same logical order as a human reader.
    heading = Paragraph(
        f"<b>{escape(title)} | {escape(company)}</b>  "
        f"<font name='Helvetica' size='8.4' color='#667482'>| {escape(dates)}</font>",
        styles["Role"]
    )
    # Keep the role title, employer, and dates together. Let the summary
    # and bullets flow independently so a short remaining space is not wasted
    # merely because the complete role lead cannot fit before a page break.
    lead = [heading]
    if location:
        lead.append(P(escape(location), "RoleMeta"))
    if summary:
        lead.append(P(summary, "BodySmall"))
    if keep_all:
        # Keep this role intact when it falls near a page boundary. This avoids
        # leaving its title/summary at the foot of one page and bullets at the
        # top of the next.
        flow = [KeepTogether(lead + [bullet(item) for item in bullets] + [Spacer(1, 1.5)])]
    else:
        flow = [KeepTogether(lead)]
        flow.extend(bullet(item) for item in bullets)
        flow.append(Spacer(1, 1.5))
    return flow


def page_frame(canvas, doc):
    canvas.saveState()
    width, height = A4
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.55)
    canvas.line(15*mm, 12*mm, width-15*mm, 12*mm)
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(MUTED)
    canvas.drawString(15*mm, 7.5*mm, "OLAMIDE OLANIPEKUN  |  PRODUCT MANAGEMENT")
    canvas.drawRightString(width-15*mm, 7.5*mm, f"{doc.page}")
    if doc.page > 1:
        canvas.setFont("Helvetica-Bold", 7.5)
        canvas.setFillColor(NAVY)
        canvas.drawString(15*mm, height-10*mm, "OLAMIDE OLANIPEKUN  |  PRODUCT MANAGER RÉSUMÉ")
        canvas.setStrokeColor(LINE)
        canvas.line(15*mm, height-12*mm, width-15*mm, height-12*mm)
    canvas.restoreState()


doc = SimpleDocTemplate(
    str(OUT), pagesize=A4, rightMargin=13*mm, leftMargin=13*mm,
    topMargin=14*mm, bottomMargin=15*mm,
    title="Olamide Olanipekun - Product Manager Resume",
    author="Olamide Olanipekun",
    subject="Technical Product Management, Growth, Web3 and Fintech",
)
story = []

story.append(P("OLAMIDE OLANIPEKUN", "Name"))
story.append(P("TECHNICAL PRODUCT MANAGER  |  PRODUCT STRATEGY, ANALYTICS &amp; GROWTH", "Headline"))
story.append(P(
    '<link href="https://www.linkedin.com/in/olanipekun-olamide-flux-939a34235/" color="#1876B9">LinkedIn</link>  &nbsp;|&nbsp; '
    '<link href="https://olamide-olanipekun.vercel.app/#/" color="#1876B9">Portfolio</link>  &nbsp;|&nbsp; '
    '<link href="https://github.com/Flux-web3" color="#1876B9">GitHub</link>  &nbsp;|&nbsp; '
    '<link href="https://t.me/king_flux" color="#1876B9">Telegram</link>', "Contact"))

story.extend(section("Professional Summary"))
story.append(P(
    "Technical Product Manager with <b>4+ years of hands-on product and project management</b> within <b>7+ years</b> "
    "across product, growth, operations, marketing, community and customer experience. Leads discovery-to-launch work "
    "through research, requirements, prioritisation, prototypes, analytics and cross-functional delivery. Technical fluency "
    "across Web3 products, APIs, data analysis, product architecture and AI-assisted development.", "Summary"))

metrics = Table([[
    P("<b>$30M+</b><br/><font color='#667482'>platform volume in ~6 months</font>"),
    P("<b>40%</b><br/><font color='#667482'>activation improvement contributed to</font>"),
    P("<b>30%</b><br/><font color='#667482'>YNX workflow bottlenecks reduced</font>"),
    P("<b>8-person</b><br/><font color='#667482'>Debonk team led</font>")
]], colWidths=[45*mm,45*mm,45*mm,45*mm])
metrics.setStyle(TableStyle([
    ("BACKGROUND",(0,0),(-1,-1),PALE),("BOX",(0,0),(-1,-1),0.5,LINE),
    ("INNERGRID",(0,0),(-1,-1),0.35,LINE),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
    ("ALIGN",(0,0),(-1,-1),"CENTER"),("LEFTPADDING",(0,0),(-1,-1),5),
    ("RIGHTPADDING",(0,0),(-1,-1),5),("TOPPADDING",(0,0),(-1,-1),5),
    ("BOTTOMPADDING",(0,0),(-1,-1),5)
]))
story.append(metrics)

story.extend(section("Core Product Capabilities"))
story.append(P(
    "<b>Strategy:</b> discovery, user research, market analysis, opportunity assessment and roadmaps. "
    "<b>Definition:</b> PRDs, user stories, acceptance criteria, journeys, MVP scope, RICE and MoSCoW. "
    "<b>Delivery:</b> Agile, Scrum, Kanban, sprint/backlog management, UAT and release readiness. "
    "<b>Analytics:</b> SQL, Mixpanel, Amplitude, Dune, KPI/funnel analysis and experimentation. "
    "<b>Technical:</b> APIs, integrations, architecture, wireframes, prototypes and AI-assisted development.", "Skill"))

story.extend(section("Professional Experience"))
story.extend(role("Product Manager | Growth Lead", "YNX", "Apr 2025 - May 2026", "",
    "Led product development and growth from discovery through launch. Built and owned the YNX community from scratch, then sourced moderators, marketing talent and developers for operations, growth and product delivery.",
    [
        "Led the MVP workstream from requirements and prioritised backlog through engineering delivery and launch; partnered with founders on product direction, roadmap and opportunity decisions.",
        "Created user flows, UI/UX wireframes and interactive prototypes to validate concepts and clarify implementation.",
        "Coordinated sprint planning, dependencies, testing and launch readiness across engineering, operations and growth; market research and process improvements contributed to a <b>30% reduction in workflow bottlenecks</b>.",
        "Supported grants and fundraising initiatives while sourcing moderators, marketing talent and developers for community, growth and product delivery."
    ]))
story.extend(role("Product Manager", "Dextopus", "Aug 2025 - Feb 2026", "",
    "Translated business, partner and user needs into product requirements and delivery priorities for a fintech product team.",
    [
        "Produced user flows, wireframes and prototypes; clarified implementation trade-offs with developers and aligned requirements across technical and business contributors.",
        "Reviewed end-to-end workflows and usability, incorporating partner and user feedback into iterative product improvements."
    ]))
story.extend(role("Product Manager", "Deserialise.xyz | Web3 swap aggregator", "Apr 2024 - May 2025", "",
    "Led product and ecosystem operations for a best-price digital-asset swap aggregator. The wider team processed <b>$30M+ in platform volume within roughly six months</b>.",
    [
        "Positioned the product around the <b>Eclipse chain launch</b> and focused initial go-to-market on Asia, which became its largest user region.",
        "Improved onboarding and engagement journeys, contributing to a reported <b>40% activation improvement</b>.",
        "Coordinated product messaging and ecosystem campaigns with product and engineering contributors."
    ]))

# Page two continues with earlier and project-based experience.
story.extend(section("Professional Experience (Continued)"))
story.extend(role("Product Manager | Team Lead", "Debonk Bot", "Jun 2025 - Jan 2026", "",
    "Led product planning and team execution for a Web3 bot project.",
    [
        "Led an eight-person team, mapping bot user journeys and creating wireframes, design references and prototypes.",
        "Translated product needs into structured tasks, delivery priorities and clear contributor responsibilities."
    ]))
story.extend(role("Product Manager & Growth Operations Lead", "Limitless Prop Firm", "May 2022 - Dec 2023", "",
    "The broader employer engagement ran May 2022-Dec 2023; the Product Manager & Growth Operations Lead title began Sep 2022, alongside a concurrent community and customer-support appointment.",
    [
        "Built Discord and Telegram communities beyond <b>5,000 members</b> through onboarding, moderation, announcements and engagement campaigns.",
        "Coordinated a six-person community team and a separate two-person website-support team; introduced Zendesk ticketing, triage and escalation workflows with approximately <b>5-15-minute response times</b>.",
        "Configured Discord moderation, security, ticketing and alert bots, and tailored Telegram automation to improve community operations."
    ]))
story.extend(role("Community Management & Growth Contributor", "Betboom", "Jan 2020 - Sep 2021", "",
    "Built and supported Discord and Telegram communities for an audience of approximately <b>50,000 members</b>.",
    [
        "Managed onboarding, project communications, engagement campaigns and member feedback across community channels.",
        "Supported member enquiries and surfaced recurring questions and issues to project stakeholders."
    ]))

story.extend(section("Selected Product Work"))
story.append(KeepTogether([
    P("FortaFlow | Independent Product Build", "ProjectTitle"),
    P("AI-assisted trading-strategy research and validation for crypto and forex. Scope includes versioned rules, reproducible historical testing, risk/performance review and read-only market intelligence. Quantitative reliability and reproducible-backtesting work has merged; Strategy Builder and bounded MAVI provider qualification remain staged. <b>No live order execution.</b>"),
    Spacer(1,2)
]))
story.append(KeepTogether([
    P("SYNODOS | Prediction-Market Intelligence", "ProjectTitle"),
    P("Prediction-market research and paper trading with separate probability/value and price-scalp workflows, central risk controls and immutable decision reports. The current foundation uses deterministic synthetic markets; live venue integration and real-money execution are excluded."),
    Spacer(1,2)
]))
story.append(KeepTogether([
    P("SPATIUM | Crypto Market Intelligence", "ProjectTitle"),
    P("Crypto Spot and linear-perpetual monitoring that separates volume anomalies from liquidity/tradeability checks and groups related Telegram alerts. Telegram/Mini App runtime is deployed; market-data rights and strategy validation remain gates. No order execution."),
    Spacer(1,2)
]))
story.append(KeepTogether([
    P("Capstone", "ProjectTitle"),
    P("Ran discovery and a 19-response traveller survey, prioritised P0/P1/P2 scope and built a React/TypeScript browser prototype for travel planning, budgeting and itinerary organisation. Itinerary drafts use seeded templates.")
]))

story.extend(section("Tools &amp; Technologies"))
story.append(P(
    "<b>Product &amp; collaboration:</b> Notion, Jira, Trello, ClickUp, Monday.com, Asana, Confluence and Slack. "
    "<b>Analytics:</b> Mixpanel, Amplitude, SQL (basic-intermediate; joins) and Dune. "
    "<b>Design &amp; delivery:</b> Figma, GitHub, Vercel, Supabase and AWS. "
    "<b>Automation &amp; support:</b> Zapier, n8n and Zendesk. "
    "<b>AI &amp; communications:</b> Claude, ChatGPT, Claude Code, Discord and Telegram.", "Skill"))

story.extend(section("Education &amp; Professional Development"))
story.append(P("<b>B.Sc. (Ed.), Mathematics and Education</b> | <b>Second Class Upper</b>"))
story.append(P(
    "Professional learning: Introduction to SQL; Intermediate SQL; Joining Data in SQL; Data Manipulation in SQL; "
    "PostgreSQL Summary Statistics and Window Functions; Introduction to Data; Introduction to Data Literacy; "
    "Communicating Data Insights; Understanding Artificial Intelligence.", "Skill"))

doc.build(story, onFirstPage=page_frame, onLaterPages=page_frame)
print(f"Wrote {OUT}")
