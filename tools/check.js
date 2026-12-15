/* Renders every page of index.html in Node against a minimal DOM shim, then
   checks the produced markup. Catches: runtime throws in page functions,
   `undefined` leaking into output, h1 count, heading-level skips, unresolved
   template placeholders, and links pointing at nothing.
   Run:  node tools/check.js                                                  */
const fs = require('fs');
const path = require('path');

const file = path.join(__dirname, '..', 'index.html');
const html = fs.readFileSync(file, 'utf8');

/* --- a DOM shim just deep enough for module-level code to execute ---------- */
const noop = () => {};
const el = () => new Proxy(function () {}, {
  get(t, k) {
    if (k === 'classList') return { add: noop, remove: noop, toggle: noop, contains: () => false };
    if (k === 'style') return {};
    if (k === 'dataset') return {};
    if (k === 'children' || k === 'childNodes') return [];
    if (k === 'textContent' || k === 'innerHTML' || k === 'value') return '';
    if (k === Symbol.toPrimitive || k === 'toString') return () => '';
    return el();
  },
  set: () => true,
  apply: () => el()
});

global.window = new Proxy({}, {
  get(t, k) {
    if (k === 'matchMedia') return () => ({ matches: false, addEventListener: noop, addListener: noop });
    if (k === 'location') return { hash: '#/', pathname: '/', href: 'http://localhost/' };
    if (k === 'requestAnimationFrame') return noop;
    if (k === 'addEventListener' || k === 'removeEventListener' || k === 'scrollTo') return noop;
    if (k === 'IntersectionObserver') return class { observe() {} unobserve() {} disconnect() {} };
    if (k === 'getComputedStyle') return () => ({ getPropertyValue: () => '' });
    return el();
  },
  set: () => true
});
global.document = new Proxy({}, {
  get(t, k) {
    if (k === 'querySelectorAll' || k === 'getElementsByTagName') return () => [];
    if (k === 'querySelector' || k === 'getElementById') return () => el();
    if (k === 'addEventListener' || k === 'removeEventListener') return noop;
    if (k === 'createElement') return () => el();
    if (k === 'title') return '';
    return el();
  },
  set: () => true
});
global.IntersectionObserver = class { observe() {} unobserve() {} disconnect() {} };
global.requestAnimationFrame = noop;
global.matchMedia = () => ({ matches: false, addEventListener: noop, addListener: noop });
global.location = { hash: '#/', pathname: '/' };
global.navigator = { userAgent: 'node' };

/* --- pull the main script block and expose its page functions -------------- */
const blocks = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
const js = blocks.reduce((a, b) => (b.length > a.length ? b : a), '');

const PAGES = ['Home', 'About', 'Experience', 'Projects', 'ProductDecisions', 'Thinking', 'Skills', 'Resume', 'Contact'];
let mod;
try {
  mod = new Function(js + `\nreturn { ${PAGES.join(',')}, NAV, PROFILE, SOCIALS, CERTS, EXPERIENCE, CLIENTS, EDUCATION, routes: typeof ROUTES!=='undefined'?ROUTES:null };`)();
} catch (e) {
  console.error('FATAL: module body threw:', e.message);
  process.exit(1);
}

let fails = 0;
const fail = (...a) => { fails++; console.log('  FAIL', ...a); };

console.log('Rendering ' + PAGES.length + ' pages\n');
const rendered = {};
for (const name of PAGES) {
  let out;
  try { out = mod[name](); } catch (e) { fail(name + ' threw:', e.message); continue; }
  rendered[name] = out;

  const h1 = (out.match(/<h1[\s>]/g) || []).length;
  if (h1 !== 1) fail(`${name}: expected exactly 1 <h1>, found ${h1}`);

  if (/undefined/.test(out)) {
    const ctx = out.match(/.{0,60}undefined.{0,60}/)[0].replace(/\s+/g, ' ');
    fail(`${name}: "undefined" in output → …${ctx}…`);
  }
  if (/\bnull\b/.test(out)) {
    const ctx = out.match(/.{0,60}\bnull\b.{0,60}/)[0].replace(/\s+/g, ' ');
    fail(`${name}: "null" in output → …${ctx}…`);
  }
  if (/\$\{/.test(out)) fail(`${name}: unresolved \${} placeholder`);
  if (/\[object Object\]/.test(out)) fail(`${name}: [object Object] in output`);

  // heading levels must not skip (h1 -> h3 with no h2 between)
  const levels = [...out.matchAll(/<h([1-6])[\s>]/g)].map(m => +m[1]);
  let prev = 0;
  for (const l of levels) {
    if (prev && l > prev + 1) { fail(`${name}: heading skip h${prev} → h${l}`); break; }
    prev = l;
  }
  console.log(`  ${name.padEnd(11)} ${String(out.length).padStart(6)} chars  h1:${h1}  headings:${levels.length}`);
}

/* --- homepage résumé CTA must open the résumé selection page --------------- */
const homeCtaText = '>Download Resume';
const homeCtaTextIndex = rendered.Home?.indexOf(homeCtaText) ?? -1;
if (homeCtaTextIndex < 0) {
  fail('Home: missing Download Resume CTA');
} else {
  const anchorStart = rendered.Home.lastIndexOf('<a', homeCtaTextIndex);
  const anchorEnd = rendered.Home.indexOf('</a>', homeCtaTextIndex);
  const homeResumeCta = rendered.Home.slice(anchorStart, anchorEnd + 4);
  if (!homeResumeCta.includes('href="#/resume"'))
    fail('Home: Download Resume must navigate to #/resume');
  if (homeResumeCta.includes(' download') || homeResumeCta.includes('\\ndownload'))
    fail('Home: Download Resume must not directly download a PDF');
}

/* --- internal hash links must resolve to a real route --------------------- */
const validPaths = new Set(mod.NAV.map(n => n.path));
const bad = new Set();
for (const [name, out] of Object.entries(rendered)) {
  for (const m of out.matchAll(/href="#(\/[a-z-]*)"/g)) {
    if (!validPaths.has(m[1])) bad.add(`${name} → #${m[1]}`);
  }
}
if (bad.size) { fails++; console.log('\n  FAIL unknown internal routes:', [...bad].join(', ')); }

/* --- every external link must be https, and carry rel=noopener ------------- */
for (const [name, out] of Object.entries(rendered)) {
  for (const m of out.matchAll(/<a[^>]+href="(https?:[^"]+)"[^>]*>/g)) {
    if (m[1].startsWith('http://')) fail(`${name}: insecure http link ${m[1]}`);
    if (/target="_blank"/.test(m[0]) && !/rel="noopener/.test(m[0]))
      fail(`${name}: target=_blank without rel=noopener → ${m[1]}`);
  }
}


/* --- product case-study truth and discoverability ------------------------- */
for (const pageName of ['Home', 'Projects']) {
  const out = rendered[pageName] || '';
  for (const product of ['FortaFlow', 'SYNODOS', 'SPATIUM']) {
    if (!out.includes(product)) fail(pageName + ': missing ' + product + ' product entry');
  }
  if (!out.includes('product-decisions')) fail(pageName + ': missing product decision route');
}
if (!mod.routes || !mod.routes['/product-decisions'])
  fail('Product decisions page must be registered at /product-decisions');
const decisionPage = rendered.ProductDecisions || '';
for (const required of [
  'FortaFlow', 'SYNODOS', 'SPATIUM',
  'Features I deliberately excluded, dropped or deferred',
  'Current implementation evidence and limitations',
  'no live order writes', 'synthetic', 'S05 strategy',
  'user-authored rules', 'MAVI'
]) {
  if (!decisionPage.toLowerCase().includes(required.toLowerCase()))
    fail('Product decisions: missing expected disclosure "' + required + '"');
}
if (!decisionPage.includes('not yet implemented') ||
    !decisionPage.includes('not a completed implementation'))
  fail('Product decisions: approved SPATIUM rule direction must remain distinct from implementation');
if (!decisionPage.includes('What this does not claim') ||
    !decisionPage.includes('a production-ready platform'))
  fail('Product decisions: production-readiness limitations must be explicit');
if (!mod.NAV.some(n => n.path === '/product-decisions'))
  fail('Product decisions route must be discoverable in primary navigation');

/* --- résumé links must all agree with the resumeReady flag ---------------- */
const pdf = mod.PROFILE.resumeFile;
const pdfExists = fs.existsSync(path.join(__dirname, '..', pdf));
if (mod.PROFILE.resumeReady && !pdfExists) fail(`resumeReady is true but ${pdf} is missing`);
for (const [name, out] of Object.entries(rendered)) {
  if (out.includes(pdf) && !mod.PROFILE.resumeReady) fail(`${name}: links to ${pdf} while resumeReady is false`);
}

/* --- Community résumé browser view must embed the single PDF source -------- */
const communityPage = path.join(__dirname, '..', 'community-resume.html');
if (!fs.existsSync(communityPage)) fail('community-resume.html is missing');
else {
  const communityHtml = fs.readFileSync(communityPage, 'utf8');
  if (!/<title>[^<]*Community Management Résumé/i.test(communityHtml))
    fail('community-resume.html is missing its descriptive title');
  if (!communityHtml.includes('window.print()'))
    fail('community-resume.html must provide a Print / Save as PDF action');
  if (!/name="viewport"/.test(communityHtml))
    fail('community-resume.html must be responsive on mobile');
  if (!communityHtml.includes('href="/#/resume"') || communityHtml.includes('href="index.html#/resume"'))
    fail('community-resume.html must link back to the canonical résumé selector route');
  if (!communityHtml.includes('type="application/pdf"') ||
      !communityHtml.includes('Olamide_Olanipekun_Community_Management_Resume.pdf#view=FitH'))
    fail('Community résumé browser view must embed the current two-page PDF');
  if (!communityHtml.includes('Deserialise.xyz') ||
      !communityHtml.includes('$30M+') ||
      !communityHtml.includes('Second Class Upper') ||
      communityHtml.includes('University of Lagos'))
    fail('Community résumé browser view must provide accurate, accessible highlights');
  if (communityHtml.includes('flux.fx05@gmail.com') || communityHtml.includes('Lagos, Nigeria'))
    fail('Community résumé browser view must not expose personal email or home location');
}
const bindStart = html.indexOf('function bind(path){');
const bootStart = html.indexOf('/* ======================  6. BOOT');
const bindSource = html.slice(bindStart, bootStart);
const documentKeydownCount = html.split("document.addEventListener('keydown'").length - 1;
const desktopBreakpointCount = html.split("const desktopBreakpoint = window.matchMedia('(min-width:981px)'").length - 1;
if (documentKeydownCount !== 1)
  fail('Mobile Escape handling must use one global document keydown listener');
if (desktopBreakpointCount !== 1)
  fail('Mobile menu desktop-breakpoint handling must use one global media-query listener');
if (bindSource.includes("document.addEventListener('keydown'") || bindSource.includes("window.matchMedia('(min-width:981px)'"))
  fail('bind() must not register global listeners on every route render');
if (!bindSource.includes('closeCurrentMobileSheet = (returnFocus = false)'))
  fail('bind() must refresh the current mobile-menu close handler on every route render');
const renderFunctionIndex = html.indexOf('function render(){');
const bindFunctionIndex = html.indexOf('function bind(path){');
const renderSource = html.slice(renderFunctionIndex, bindFunctionIndex);
if (!renderSource.includes('closeCurrentMobileSheet?.(false);'))
  fail('render() must close the prior mobile sheet before replacing route DOM');
if (!bindSource.includes('let sheetHideTimer = null;') ||
    !bindSource.includes('clearTimeout(sheetHideTimer)') ||
    !bindSource.includes('sheetHideTimer = setTimeout'))
  fail('Mobile menu close animation must cancel a pending hide timer before reopening');
if (!bindSource.includes("document.getElementById('main')") ||
    !bindSource.includes("document.querySelector('.foot')") ||
    !bindSource.includes('pageContent.inert = open;') ||
    !bindSource.includes('footerContent.inert = open;'))
  fail('Mobile navigation must inert only the obscured main page and footer, not the sheet or header controls');
if (bindSource.includes('app.inert = open;'))
  fail('The mobile navigation sheet must never be placed inside an inert app ancestor');
if (!bindSource.includes("document.body.style.overflow = open ? 'hidden' : '';"))
  fail('Mobile navigation must continue to lock background scrolling while open');
if (!rendered.Resume || !rendered.Resume.includes('community-resume.html'))
  fail('Résumé page must link to the Community Management web résumé');
if (rendered.Resume.includes(mod.SOCIALS.email.value) ||
    rendered.Resume.includes(mod.PROFILE.location) ||
    rendered.Resume.includes('Lagos, Nigeria'))
  fail('Online résumé preview must omit personal email and home location; keep contact details on the Contact page');
if (!rendered.Resume.includes(mod.PROFILE.availability))
  fail('Online résumé preview must retain remote/hybrid availability without publishing home location');




/* --- navigation must collapse before the nine-link header overflows -------- */
const navBreakpointStart = html.indexOf('@media (max-width:1120px)');
const navBreakpointEnd = html.indexOf('@media (max-width:980px)', navBreakpointStart);
const navBreakpoint = navBreakpointStart >= 0 && navBreakpointEnd > navBreakpointStart
  ? html.slice(navBreakpointStart, navBreakpointEnd) : '';
if (!navBreakpoint.includes('.burger{display:grid}') ||
    !navBreakpoint.includes('.nav,.nav-cta{display:none}'))
  fail('Nine-link primary navigation must switch to the mobile sheet by 1120px');

/* --- full-site metadata and stale-status audit ---------------------------- */
if (!/twitter:title" content="Olamide Olanipekun \| Technical Product Manager &amp; Product Builder"/.test(html))
  fail('Twitter title must match the current portfolio positioning');
if (!/twitter:description" content="[^"]*FortaFlow, SYNODOS and SPATIUM/.test(html))
  fail('Twitter description must mention the three current product case studies');
if (/coding\/build work is paused|build is currently paused|build paused/i.test(html))
  fail('Outdated FortaFlow paused-build wording remains on a page');
if (!/Technical Product Manager and Product Builder/.test(html.slice(0,html.indexOf('</head>'))))
  fail('Structured person metadata must match the current product-management positioning');

/* --- cross-page product and experience status consistency ---------------- */
if (/Coding\/build work is currently paused|Build currently paused/.test(html))
  fail('FortaFlow copy still says development is paused');
if (!rendered.Resume.includes('SYNODOS') || !rendered.Resume.includes('SPATIUM'))
  fail('Résumé selected projects must include SYNODOS and SPATIUM');
if (!rendered.Experience.includes('staged development') ||
    !rendered.Experience.includes('not yet a production release'))
  fail('FortaFlow Experience entry must reflect staged development without claiming a full release');
/* --- portfolio docs stay aligned with the canonical site ------------------ */
const readmeText = fs.readFileSync(path.join(__dirname, '..', 'README.md'), 'utf8');
if (readmeText.includes('portfolio-site-kappa-ashy.vercel.app') || readmeText.includes('\\n\\nLive:'))
  fail('README: remove stale portfolio alias and literal newline escape');
if (!readmeText.includes('Product decision case studies') || !readmeText.includes('SYNODOS') || !readmeText.includes('SPATIUM'))
  fail('README: document all three product case studies and their boundaries');
if (!readmeText.includes('all nine routes') || !readmeText.includes('routes to the Projects page') ||
    readmeText.includes('all eight pages') || readmeText.includes('routes to Experience by design') ||
    readmeText.includes('immutable asset') || readmeText.includes('build-paused'))
  fail('README: page count, Projects route, caching policy and FortaFlow status must match the implementation');
const sitemapText = fs.readFileSync(path.join(__dirname, '..', 'sitemap.xml'), 'utf8');
if (!sitemapText.includes('<lastmod>2026-12-15</lastmod>'))
  fail('sitemap.xml: lastmod must reflect the 15 December 2026 portfolio update');

/* --- cross-file factual and résumé consistency --------------------------- */
if (!html.includes("degree:'B.Sc.Ed — Mathematics and Education'") ||
    !html.includes("school:'University of Lagos'") ||
    !html.includes("classification:'Second Class Upper'") ||
    !html.includes('${EDUCATION.school} — ${EDUCATION.where}') ||
    !html.includes('"name": "University of Lagos"'))
  fail('Portfolio Education must retain University of Lagos, the B.Sc.Ed. qualification and Second Class Upper');
const pmEducationSource = fs.readFileSync(path.join(__dirname, 'build-pm-resume.py'), 'utf8');
const communityEducationSource = fs.readFileSync(path.join(__dirname, 'build-community-resume.py'), 'utf8');
const communityResumeHtmlSource = fs.readFileSync(communityPage, 'utf8');
const resumeEducationSources = [pmEducationSource, communityEducationSource, communityResumeHtmlSource].join('\n');
if (/University of Lagos/i.test(resumeEducationSources))
  fail('The institution name must be omitted from résumé PDFs and résumé browser view');
if (/CGPA|Completed\s+20\d{2}|3\.8\/5/i.test(resumeEducationSources))
  fail('Résumé education content must not include a CGPA or graduation date');
if (!communityEducationSource.includes('Second Class Upper') ||
    !pmEducationSource.includes('Second Class Upper') ||
    !communityResumeHtmlSource.includes('Second Class Upper'))
  fail('Second Class Upper must be retained in both résumé PDF sources and the HTML fallback');
if (rendered.Resume.includes('University of Lagos'))
  fail('The Portfolio résumé page must omit the institution even though the Portfolio Education section displays it');
if (!html.includes("name:'Capstone', category:'Travel planning'"))
  fail('The travel-planning case study must be labelled simply Capstone');
if (!html.includes('itinerary drafts use seeded templates rather than a live AI model'))
  fail('Capstone summary must disclose the current template-based itinerary implementation');
if (!html.includes('The codebase includes a cross-layer Vitest suite covering components, pages, services, state, and domain logic.'))
  fail('Capstone engineering summary must describe its verified cross-layer Vitest coverage');
if (html.includes('37 test files'))
  fail('Capstone portfolio copy must not retain the outdated test-file count');

if (html.includes('"alternateName": "Flux"'))
  fail('Person structured data must not publish an unsupported alternate name');
if (!communityHtmlSafe())
  fail('Community résumé must preserve the confirmed Limitless Prop Firm 2022–2023 dates and accurate team attribution');
const communityPdfName = 'Olamide_Olanipekun_Community_Management_Resume.pdf';
if (!fs.existsSync(path.join(__dirname, '..', communityPdfName)))
  fail('Standalone Community Management PDF is missing from the site root');
if (!html.includes("communityResumeFile:'" + communityPdfName + "'") || !html.includes('communityResumeReady:true'))
  fail('Community résumé profile must point to the committed PDF and mark it ready');
if (!html.includes('Download Community Management résumé (PDF)'))
  fail('Résumé page must offer a direct Community Management PDF download');
if (!html.includes('href="community-resume.html"'))
  fail('Print-ready Community HTML fallback must remain available');
if (!html.includes("id:'bdc843d44dc16b9ae29a8349f3010284cab86ea2'"))
  fail('Introduction to Data credential must retain its verified DataCamp identifier');
if (!/linkedin:\s*\{ label:'LinkedIn',\s*value:'Olamide Olanipekun'/.test(html))
  fail('LinkedIn display name must match the portfolio owner name order');
if (html.includes('value:\'Olanipekun Olamide\'')) fail('Stale reversed LinkedIn display name found');
if (html.includes('id="printcv"')) fail('Résumé selector must not offer print-current-page as if it were a résumé download');
if (!/Both résumé versions are available as PDF downloads/.test(html))
  fail('Résumé selector must identify both résumé formats as PDF downloads');
const homeBlock = html.slice(html.indexOf('const Home = () =>'), html.indexOf('const PageHead'));
if (!homeBlock.includes('<a class="tlink" href="#/projects">All projects and prototypes'))
  fail('Homepage All projects link must route to the Projects page');
if (!/og:description" content="Technical Product Manager and product builder translating user and business needs into technical requirements, system decisions and delivery/i.test(html.slice(0, html.indexOf('</head>'))))
  fail('Open Graph description must reflect the current Technical Product Manager positioning');
const homePositioningBlock = html.slice(html.indexOf('const Home = () =>'), html.indexOf('const PageHead'));
if (!/Technical Product Manager/.test(homePositioningBlock) || !/&amp; Product Builder/.test(homePositioningBlock) ||
    !/APIs, integrations, system architecture and technical trade-offs/.test(homePositioningBlock))
  fail('Homepage must identify Technical Product Management, product building, and technical execution');
const capabilityBlock = html.slice(html.indexOf('const WHAT_I_DO = ['), html.indexOf('const METRICS = ['));
if (!/h:'Technical Product Management'/.test(capabilityBlock) || capabilityBlock.indexOf("h:'Technical Product Management'") > capabilityBlock.indexOf("h:'Product Strategy & Delivery'"))
  fail('Technical Product Management must lead the homepage capability hierarchy');
const aboutBlock = html.slice(html.indexOf('const About = () =>'), html.indexOf('const Experience = () =>'));
for (const evidence of ['Technical product ownership','On FortaFlow','On SYNODOS','On SPATIUM','acceptance criteria'])
  if (!aboutBlock.includes(evidence)) fail('About page is missing technical product evidence: ' + evidence);
const skillsBlock = html.slice(html.indexOf('const SKILLS = ['), html.indexOf('const GROWING = ['));
if (!/g:'Technical Product Management'/.test(skillsBlock) || skillsBlock.indexOf("g:'Technical Product Management'") > skillsBlock.indexOf("g:'Product Strategy & Delivery'"))
  fail('Skills must lead with Technical Product Management, not a generic technical/tool group');
const projectsBlock = html.slice(html.indexOf('const Projects = () =>'), html.indexOf('const ProductDecisions = () =>'));
for (const evidence of ['My role — FortaFlow','My role — SYNODOS','My role — SPATIUM','data-rights approval','local and synthetic'])
  if (!projectsBlock.includes(evidence)) fail('Projects page is missing product ownership or status evidence: ' + evidence);
function communityHtmlSafe() {
  const page = fs.readFileSync(communityPage, 'utf8');
  const source = fs.readFileSync(path.join(__dirname, 'build-community-resume.py'), 'utf8');
  const siteOrigin = html.match(/<link rel="canonical" href="(https:\/\/[^/]+)\/">/)?.[1];
  const communityOrigin = page.match(/<link rel="canonical" href="(https:\/\/[^/]+)\/community-resume">/)?.[1];
  return Boolean(siteOrigin && communityOrigin === siteOrigin &&
    page.includes('type="application/pdf"') &&
    page.includes('Olamide_Olanipekun_Community_Management_Resume.pdf#view=FitH') &&
    page.includes('href="/#/resume"') &&
    page.includes('href="' + siteOrigin + '/#/"') &&
    /window\.print\(\)/.test(page) &&
    /Product Manager & Growth Operations Lead/.test(source) &&
    /Sep 2022 - Dec 2023/.test(source) &&
    /Community & Customer Support Specialist/.test(source) &&
    /May 2022 - Dec 2023/.test(source) &&
    /six-person Discord and Telegram team/.test(source) &&
    /two-person website support team/.test(source) &&
    /5-15-minute response times/.test(source) &&
    /Deserialise\.xyz/.test(source) &&
    /\$30M\+/.test(source) &&
    /Eclipse chain launch/.test(source) &&
    /Second Class Upper/.test(source) &&
    !page.includes('flux.fx05@gmail.com') &&
    !page.includes('Lagos, Nigeria'));
}

/* --- dates, role uniqueness, impact attribution, and print safety ----------- */
const expectedExperience = [
  ["YNX", "Apr 2025 – May 2026"],
  ["Dextopus", "Aug 2025 – Feb 2026"],
  ["Debonk Bot", "Jun 2025 – Jan 2026"],
  ["Deserialize", "Apr 2024 – May 2025"],
  ["Limitless Prop Firm", "Sep 2022 – Dec 2023"],
  ["Gotabit", "Feb 2021 – Oct 2022"],
  ["Betboom", "Jan 2020 – Sep 2021"]
];
for (const [org, dates] of expectedExperience) {
  const re = new RegExp("org:'" + escapeRe(org) + "'[\\s\\S]{0,220}?when:'" + escapeRe(dates) + "'");
  if (!re.test(html)) fail(org + " dates must match LinkedIn: " + dates);
}
if (/org:'delabz'/i.test(html)) fail('delabz must not appear in the Experience timeline');
if ((html.match(/org:'Dextopus'/g) || []).length !== 1) fail('Dextopus / Dextopus Bridge must be represented by one Experience entry');
if (!/also:'Community & Customer support specialist · May 2022 – Dec 2023'/.test(html)) fail('Limitless community/support position is missing from Experience timeline');
if (!/const CONCURRENCY = '[^']*Betboom\/Gotabit[^']*Gotabit\/Limitless community support[^']*two Limitless positions[^']*Deserialize\/YNX[^']*YNX\/Debonk Bot[^']*YNX\/Dextopus\/Debonk Bot/.test(html)) fail('Chronology must disclose all supplied overlapping engagements');
if (!/resumeWhen:'May 2022 – Dec 2023'/.test(html)) fail('PM résumé must retain the full May 2022-Dec 2023 Limitless span');
const pmResume = html.slice(html.indexOf('const Resume = () =>'), html.indexOf('const Contact = () =>'));
if (!pmResume.includes('e.resumeWhen || e.when')) fail('PM résumé renderer must use its separate full employer date');
if (/Community & Customer support specialist/.test(pmResume)) fail('PM résumé must exclude the community-only title');
if (/50% reduction in operational bottlenecks/i.test(html)) fail('Stale 50% workflow bottleneck metric remains');
if (!html.includes('30% reduction in workflow bottlenecks at YNX')) fail('Résumé preview must use the current 30% YNX metric');
if (!/Status: staged development/.test(html) || !/crypto and forex traders/.test(html)) fail('FortaFlow audience or build status is stale');
if (!/Staged development · no live execution/.test(homeBlock) || !/read-only market-intelligence layer/.test(homeBlock)) fail('Homepage FortaFlow teaser must state its staged, read-only MVP boundary');
if (!/Built and owned the YNX community from scratch/.test(html) || !/Sourced moderator talent to support community moderation, and sourced marketing talent and developers/.test(html)) fail('YNX community ownership and talent sourcing must remain visible in Experience');
if (!html.includes("when:'Apr 2025 – May 2026'") || html.includes("when:'Jun 2025 – 2026'"))
  fail('YNX chronology must match the current LinkedIn Apr 2025–May 2026 range');
if (!html.includes("l:'Deserialize swap volume in its first six months'"))
  fail('The $30M metric must be attributed to Deserialize, not an unspecified product');
if (!html.includes("Deserialize, a Web3 swap aggregator, processed over $30M in transaction volume in its first six months (team outcome)."))
  fail('Résumé impact bullet must identify Deserialize as the swap aggregator and preserve team attribution');
const communityPrintCss = communityPage && fs.existsSync(communityPage) ? fs.readFileSync(communityPage, 'utf8') : '';
if (!/\.viewer\{[^}]*height:/.test(communityPrintCss) || !/\.viewer object\{[^}]*width:100%[^}]*height:100%/.test(communityPrintCss))
  fail('Community résumé browser view must size the embedded PDF for screen viewing');
if (!/@media print/.test(communityPrintCss) || !/window\.print\(\)/.test(communityPrintCss))
  fail('Community résumé browser view must retain a print path');

/* --- cross-cutting portfolio content and responsive safeguards ----------- */
const processBlock = html.slice(html.indexOf('const PROCESS = ['), html.indexOf('const SKILLS = ['));
if (!processBlock.startsWith('const PROCESS = [') || (processBlock.match(/\{ n:'0[1-7]', h:'/g) || []).length !== 7)
  fail('Product Thinking must define seven numbered stages');
if (!/html\.dataset\.theme|html\[data-theme/.test(html) || !/\.chips\{display:flex;flex-wrap:wrap;gap:7px\}/.test(html))
  fail('Theme and wrapping chip styles must remain present');
if (!/grid-template-columns:minmax\(0,1fr\)/.test(html.slice(html.indexOf('@media (max-width:980px)'), html.indexOf('@media (max-width:720px)'))))
  fail('Main layout must collapse to a single column at tablet/mobile widths');
if (/label:'thinking'[\s\S]{0,250}Seven stages/.test(html) && (processBlock.match(/\{ n:'0[1-7]', h:'/g) || []).length !== 7)
  fail('Thinking page description and stage count disagree');

/* --- referenced local assets must exist ---------------------------------- */
for (const m of html.matchAll(/(?:href|src|content)="((?!https?:|mailto:|#|data:)[\w./-]+\.(?:png|svg|pdf|ico|xml|css|js))"/g)) {
  if (!fs.existsSync(path.join(__dirname, '..', m[1]))) fail(`missing local asset: ${m[1]}`);
}

/* --- share images must be ABSOLUTE, or the card renders blank ------------- */
for (const key of ['og:image', 'og:image:secure_url', 'twitter:image']) {
  const re = new RegExp(`<meta (?:property|name)="${key.replace(/:/g, ':')}" content="([^"]+)"`);
  const m = html.match(re);
  if (!m) { fail(`missing <meta ${key}>`); continue; }
  if (!/^https:\/\//.test(m[1]))
    fail(`${key} must be an absolute https URL (social crawlers will not resolve "${m[1]}")`);
  const local = m[1].split('/').pop();
  if (!fs.existsSync(path.join(__dirname, '..', local)))
    fail(`${key} points at ${local}, which is not in the site root`);
}

/* --- one origin everywhere: canonical, social cards, robots, sitemap,
   standalone résumé, and the maintainer README ----------------------------- */
const root = path.join(__dirname, '..');
const head = html.slice(0, html.indexOf('</head>'));
const canonicalOrigin = head.match(/<link rel="canonical" href="(https:\/\/[^/]+)\/">/)?.[1];
if (!canonicalOrigin) {
  fail('Main page is missing a valid https canonical origin');
} else {
  const metaContent = (key) => {
    const match = head.match(new RegExp('<meta (?:property|name)="' + key + '" content="([^"]+)"'));
    return match?.[1] || '';
  };
  if (metaContent('og:url') !== canonicalOrigin + '/')
    fail('og:url must match the main page canonical origin');
  for (const key of ['og:image', 'og:image:secure_url', 'twitter:image']) {
    const value = metaContent(key);
    if (!value.startsWith(canonicalOrigin + '/'))
      fail(key + ' must use the same origin as the main page canonical');
  }

  const robotsPath = path.join(root, 'robots.txt');
  if (fs.existsSync(robotsPath)) {
    const robots = fs.readFileSync(robotsPath, 'utf8');
    if (!robots.includes('Sitemap: ' + canonicalOrigin + '/sitemap.xml'))
      fail('robots.txt Sitemap directive must use the main page canonical origin');
  }

  const communityPath = path.join(root, 'community-resume.html');
  if (fs.existsSync(communityPath)) {
    const community = fs.readFileSync(communityPath, 'utf8');
    if (!community.includes('<link rel="canonical" href="' + canonicalOrigin + '/community-resume">'))
      fail('Community résumé canonical must use the main page canonical origin');
    if (!community.includes('href="' + canonicalOrigin + '/#/"'))
      fail('Community résumé Portfolio links must use the main page canonical origin');
  }

  const readmePath = path.join(root, 'README.md');
  if (fs.existsSync(readmePath)) {
    const readme = fs.readFileSync(readmePath, 'utf8');
    if (!readme.includes('Portfolio: <' + canonicalOrigin + '/#/>'))
      fail('README portfolio URL must use the main page canonical origin');
    if (!readme.includes('<' + canonicalOrigin + '>'))
      fail('README production URL must use the main page canonical origin');
  }

  console.log('\n  site origin: ' + canonicalOrigin);
}

/* --- sitemap route and lastmod integrity --------------------------------- */
const sitemapPath = path.join(root, 'sitemap.xml');
if (fs.existsSync(sitemapPath)) {
  const sitemap = fs.readFileSync(sitemapPath, 'utf8');
  if (canonicalOrigin && (
      !sitemap.includes('<loc>' + canonicalOrigin + '/</loc>') ||
      !sitemap.includes('<loc>' + canonicalOrigin + '/community-resume</loc>')
    ))
    fail('Sitemap must publish the main page and clean Community résumé URLs on the same canonical origin');
  const lastmods = [...sitemap.matchAll(/<lastmod>(\d{4}-\d{2}-\d{2})<\/lastmod>/g)].map(m => m[1]);
  if (lastmods.length !== 2)
    fail('Sitemap must contain exactly two ISO-format lastmod values');
  else {
    if (lastmods[0] !== lastmods[1])
      fail('Both sitemap URLs must have the same lastmod date');
    for (const date of lastmods) {
      const parsed = new Date(date + 'T00:00:00Z');
      if (!Number.isFinite(parsed.getTime()) || parsed.toISOString().slice(0, 10) !== date)
        fail('Sitemap lastmod must be a valid YYYY-MM-DD date');
      else if (date > new Date().toISOString().slice(0, 10))
        fail('Sitemap lastmod must not be in the future');
    }
  }
}

/* --- domain migration helper must keep all public URLs in sync ------------ */
const setSiteUrlPath = path.join(__dirname, 'set-site-url.sh');
if (fs.existsSync(setSiteUrlPath)) {
  const setSiteUrl = fs.readFileSync(setSiteUrlPath, 'utf8');
  if (!setSiteUrl.includes('community-resume.html') || !setSiteUrl.includes('README.md'))
    fail('set-site-url.sh must update the standalone résumé and maintainer README as well as the main metadata files');
  if (!setSiteUrl.includes('perl -0pi') || !setSiteUrl.includes('OLD_ORIGIN'))
    fail('set-site-url.sh must replace origins literally, not as an unescaped regular expression');
}
/* --- vercel.json must be valid, with only keys Vercel accepts ------------- */
const vjPath = path.join(root, 'vercel.json');
if (fs.existsSync(vjPath)) {
  let vj;
  try { vj = JSON.parse(fs.readFileSync(vjPath, 'utf8')); }
  catch (e) { fail('vercel.json is not valid JSON: ' + e.message); }
  if (vj) {
    for (const h of vj.headers || []) {
      for (const k of Object.keys(h)) {
        if (!['source', 'headers', 'has', 'missing'].includes(k))
          fail(`vercel.json: "${k}" is not a valid key in a headers rule — deploy will be rejected`);
      }
    }
  }
}

/* --- fixed résumé URL, safe CI permissions, and current runner actions ----- */
if (fs.existsSync(vjPath)) {
  const vjPolicy = JSON.parse(fs.readFileSync(vjPath, 'utf8'));
  const pdfRule = (vjPolicy.headers || []).find(h => (h.source || '').endsWith('\\.pdf'));
  const pdfCache = (pdfRule?.headers || []).find(h => (h.key || '').toLowerCase() === 'cache-control')?.value;
  if (pdfCache !== 'public, max-age=0, must-revalidate')
    fail('Product Manager PDF must revalidate; do not cache the fixed résumé URL as immutable');
  const assetRule = (vjPolicy.headers || []).find(h => (h.source || '').includes('svg|png'));
  const assetCache = (assetRule?.headers || []).find(h => (h.key || '').toLowerCase() === 'cache-control')?.value;
  if (assetCache !== 'public, max-age=86400, stale-while-revalidate=604800')
    fail('Stable-named public assets must use bounded caching, not a year-long immutable cache');
  if ((vjPolicy.headers || []).some(h => (h.headers || []).some(x =>
      (x.key || '').toLowerCase() === 'cache-control' && /immutable/i.test(x.value || ''))))
    fail('No stable-named public asset may be cached as immutable');
}
const workflowPath = path.join(root, '.github', 'workflows', 'portfolio-check.yml');
if (fs.existsSync(workflowPath)) {
  const workflow = fs.readFileSync(workflowPath, 'utf8');
  const workflowLines = workflow.split('\n');
  const jobsLine = workflowLines.indexOf('jobs:');
  const validateLine = workflowLines.indexOf('  validate:');
  const publishLine = workflowLines.indexOf('  publish-community-pdf:');
  const topPermissions = jobsLine >= 0 ? workflowLines.slice(0, jobsLine) : [];
  const validateJob = validateLine >= 0 && publishLine > validateLine ? workflowLines.slice(validateLine, publishLine) : [];
  const publishJob = publishLine >= 0 ? workflowLines.slice(publishLine) : [];
  const permissionIs = (lines, value) => lines.some((line, i) =>
    line.trim() === 'permissions:' && lines[i + 1]?.trim() === 'contents: ' + value
  );
  if (!permissionIs(topPermissions, 'read'))
    fail('Workflow-wide permissions must remain read-only');
  if (!validateJob.length || permissionIs(validateJob, 'write') ||
      validateJob.some(line => line.includes('persist-credentials: true') || line.includes('git push')))
    fail('General validation job must not receive a write-capable token or push to the repository');
  if (!publishJob.join('\n').includes("if: github.event_name == 'push' && github.ref == 'refs/heads/main'") ||
      !publishJob.includes('    needs: validate') ||
      !permissionIs(publishJob, 'write') ||
      !publishJob.some(line => line.trim() === 'persist-credentials: true') ||
      !publishJob.some(line => line.includes('git push origin HEAD:main')) ||
      !publishJob.some(line => line.includes('python tools/check-community-resume.py --generated-only')) ||
      !publishJob.some(line => line.includes('python tools/build-pm-resume.py /tmp/product-manager-generated.pdf')) ||
      !publishJob.some(line => line.includes('python tools/check-pm-resume.py --generated-only /tmp/product-manager-generated.pdf')) ||
      !publishJob.some(line => line.includes('git add Olamide-Olanipekun-Product-Manager.pdf Olamide_Olanipekun_Community_Management_Resume.pdf')))
    fail('PDF publishing must be limited to a post-validation job on trusted main pushes, with a regenerated and validated PDF');
  if (!workflow.includes('actions/checkout@v7') || !workflow.includes('actions/setup-node@v7') || !workflow.includes('actions/setup-python@v7'))
    fail('Portfolio validation workflow must use current Node 24-compatible official actions');
}

/* --- the phone number must always route to WhatsApp, never tel: or text ---- */
const wa = mod.SOCIALS && mod.SOCIALS.whatsapp;
if (wa && wa.url) {
  if (!/^https:\/\/wa\.me\/\d{8,15}(\?|$)/.test(wa.url))
    fail(`SOCIALS.whatsapp.url must be a wa.me deep link, got "${wa.url}"`);
  const digits = (wa.value || '').replace(/\D/g, '');
  if (digits && !wa.url.includes(digits))
    fail(`SOCIALS.whatsapp: displayed number ${wa.value} does not match the wa.me link`);
  for (const [name, out] of Object.entries(rendered)) {
    if (/href="tel:/.test(out)) fail(`${name}: tel: link found — the number must open WhatsApp`);
    // every occurrence of the displayed number has to sit inside a wa.me anchor
    for (const m of out.matchAll(new RegExp(escapeRe(wa.value), 'g'))) {
      const open = out.lastIndexOf('<a', m.index);
      const close = out.lastIndexOf('</a>', m.index);
      const inAnchor = open > close;
      const anchor = inAnchor ? out.slice(open, out.indexOf('>', open)) : '';
      if (!inAnchor || !anchor.includes('wa.me'))
        fail(`${name}: "${wa.value}" is rendered outside a wa.me link — clicking it would not open WhatsApp`);
    }
  }
}
function escapeRe(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }

console.log('\n' + (fails ? `${fails} problem(s) found.` : 'All checks passed.'));
process.exit(fails ? 1 : 0);
