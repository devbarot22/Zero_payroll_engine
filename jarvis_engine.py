import os
import json
import re
from datetime import datetime, timezone
from google import genai
from google.genai import types

MODEL_ID = "gemini-3.5-flash-lite"

DATA_FILE = "data/tools.json"
SHORTS_FILE = "data/shorts_queue.json"
PUBLIC_DIR = "public"

os.makedirs("data", exist_ok=True)
os.makedirs(f"{PUBLIC_DIR}/tools", exist_ok=True)


def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def fallback_starter_tools():
    return [
        {
            "name": "RelayDesk AI",
            "category": "Customer Support Agents",
            "tagline": "Cut support payroll while answering US leads 24/7",
            "starting_price_usd": "$49/mo",
            "replaces_role": "Tier-1 Support Rep ($3,200/mo)",
            "roi_summary": "Handles repetitive billing and onboarding tickets automatically during off-hours. Capturing even two extra US customers a month covers the subscription many times over.",
            "pros": [
                "Instant US time-zone coverage",
                "Connects to helpdesk and CRM webhooks",
                "Escalates complex tickets with full context"
            ],
            "cons": [
                "Requires 30 minutes of initial FAQ tuning",
                "Usage tiers scale with ticket volume"
            ],
            "official_url": "https://example.com/relaydesk",
            "short_script": "Hiring a US support rep costs over three thousand dollars a month before benefits. RelayDesk AI answers routine customer questions in seconds for forty-nine dollars a month. Set your rules once, let AI handle repetitive tickets, and keep your margins."
        }
    ]


def discover_new_tools(existing_names):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("GEMINI_API_KEY not set; using starter fallback entry.")
        return [] if existing_names else fallback_starter_tools()

    client = genai.Client(api_key=api_key)
    prompt = f"""
    You are a US B2B SaaS analyst writing for American solo founders and small businesses.
    Generate 3 real, high-demand AI or workflow automation software tools that help US businesses cut payroll overhead.
    Do NOT include any of these already listed tools: {', '.join(existing_names) if existing_names else 'None'}.

    Return ONLY a valid JSON array of 3 objects with these exact keys:
    - "name": Tool name
    - "category": e.g., "AI Sales & CRM", "Automated Bookkeeping", "AI Video & Content", "Customer Support Agents"
    - "tagline": Punchy 8-word emotional + ROI hook for US founders
    - "starting_price_usd": Exact starting monthly price in USD (e.g., "$29/mo" or "Free tier / $20/mo")
    - "replaces_role": Which expensive US hire or agency cost this reduces (e.g., "Part-Time Bookkeeper ($2,500/mo)")
    - "roi_summary": 2-sentence practical breakdown in American English explaining how it pays for itself
    - "pros": Array of 3 specific strengths
    - "cons": Array of 2 honest limitations
    - "official_url": Official homepage URL
    - "short_script": High-retention 35-second YouTube Shorts voiceover script starting with a bold hook.
    """

    response = client.models.generate_content(
        model=MODEL_ID,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.7,
        ),
    )
    return json.loads(response.text)


def build_site(tools):
    base_url = "https://zero-payroll-engine.barotdev02.workers.dev"
    sitemap_urls = [f"{base_url}/", f"{base_url}/jarvis-voice.html"]
    cards_html = ""

    for tool in tools:
        slug = slugify(tool["name"])
        page_url = f"{base_url}/tools/{slug}.html"
        sitemap_urls.append(page_url)

        pros_li = "".join(f"<li>✅ {p}</li>" for p in tool["pros"])
        cons_li = "".join(f"<li>⚠️ {c}</li>" for c in tool["cons"])

        tool_page = f"""<!DOCTYPE html>
<html lang="en-US">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{tool['name']} Pricing &amp; ROI (2026) — ZeroPayroll</title>
  <meta name="description" content="{tool['tagline']}. Starting at {tool['starting_price_usd']}." />
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0b0f19; color: #f1f5f9; max-width: 780px; margin: 0 auto; padding: 2rem 1rem; line-height: 1.6; }}
    a {{ color: #38bdf8; text-decoration: none; }}
    .badge {{ background: #1e293b; color: #38bdf8; padding: 4px 10px; border-radius: 6px; font-size: 0.85rem; font-weight: 600; }}
    .card {{ background: #111827; border: 1px solid #1f2937; border-radius: 12px; padding: 1.5rem; margin-top: 1.5rem; }}
    .cta {{ display: inline-block; background: #10b981; color: #052e16; font-weight: 700; padding: 12px 24px; border-radius: 8px; margin-top: 1rem; }}
  </style>
</head>
<body>
  <a href="/">← Back to ZeroPayroll Directory</a>
  <div class="card">
    <span class="badge">{tool['category']}</span>
    <h1>{tool['name']}: {tool['tagline']}</h1>
    <p><strong>Starting Price:</strong> {tool['starting_price_usd']} &nbsp;|&nbsp; <strong>Offsets:</strong> {tool['replaces_role']}</p>
    <p>{tool['roi_summary']}</p>
    <a class="cta" href="{tool['official_url']}" target="_blank" rel="nofollow sponsored">Explore {tool['name']} →</a>
    <h3>Key Advantages</h3>
    <ul>{pros_li}</ul>
    <h3>Trade-Offs</h3>
    <ul>{cons_li}</ul>
  </div>
</body>
</html>"""
        with open(f"{PUBLIC_DIR}/tools/{slug}.html", "w", encoding="utf-8") as f:
            f.write(tool_page)

        cards_html += f"""
        <div class="card">
          <span class="badge">{tool['category']}</span>
          <h2><a href="/tools/{slug}.html">{tool['name']}</a></h2>
          <p>{tool['tagline']}</p>
          <p class="meta">💰 {tool['starting_price_usd']} &nbsp;•&nbsp; ⚡ Offsets: {tool['replaces_role']}</p>
          <a class="btn" href="/tools/{slug}.html">View ROI Breakdown →</a>
        </div>"""

    index_html = f"""<!DOCTYPE html>
<html lang="en-US">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ZeroPayroll — High-ROI AI Tools for US Founders</title>
  <meta name="description" content="Automated directory of AI software helping US small businesses scale without bloated payroll." />
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0b0f19; color: #f1f5f9; max-width: 960px; margin: 0 auto; padding: 2rem 1rem; }}
    header {{ text-align: center; padding: 2rem 0; }}
    nav {{ text-align: center; margin-bottom: 1rem; }}
    nav a {{ color: #38bdf8; text-decoration: none; font-weight: 600; }}
    h1 {{ font-size: 2.4rem; margin-bottom: 0.5rem; }}
    .sub {{ color: #94a3b8; font-size: 1.1rem; max-width: 620px; margin: 0 auto; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1.25rem; margin-top: 2rem; }}
    .card {{ background: #111827; border: 1px solid #1f2937; border-radius: 12px; padding: 1.4rem; display: flex; flex-direction: column; justify-content: space-between; }}
    .badge {{ background: #1e293b; color: #38bdf8; padding: 3px 8px; border-radius: 5px; font-size: 0.78rem; align-self: flex-start; }}
    a {{ color: #f8fafc; text-decoration: none; }}
    .meta {{ color: #94a3b8; font-size: 0.9rem; }}
    .btn {{ color: #10b981; font-weight: 600; margin-top: 0.8rem; display: inline-block; }}
  </style>
</head>
<body>
  <header>
    <h1>ZeroPayroll</h1>
    <p class="sub">Scale US operations with lean software instead of heavy payroll.</p>
  </header>
  <nav><a href="/jarvis-voice.html">🎙️ Open Jarvis Voice HUD</a></nav>
  <div class="grid">{cards_html}</div>
</body>
</html>"""
    with open(f"{PUBLIC_DIR}/index.html", "w", encoding="utf-8") as f:
        f.write(index_html)

    urls_xml = "".join(f"<url><loc>{u}</loc></url>" for u in sitemap_urls)
    sitemap = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls_xml}</urlset>'
    with open(f"{PUBLIC_DIR}/sitemap.xml", "w", encoding="utf-8") as f:
        f.write(sitemap)


if __name__ == "__main__":
    tools = load_json(DATA_FILE, [])
    shorts_queue = load_json(SHORTS_FILE, [])
    existing_names = [t["name"] for t in tools]

    new_tools = discover_new_tools(existing_names)
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for item in new_tools:
        item["added_date"] = now_str
        tools.append(item)
        shorts_queue.append({
            "tool_name": item["name"],
            "script": item["short_script"],
            "published": False
        })

    if not tools:
        tools = fallback_starter_tools()
        for item in tools:
            item["added_date"] = now_str
            shorts_queue.append({
                "tool_name": item["name"],
                "script": item["short_script"],
                "published": False
            })

    save_json(DATA_FILE, tools)
    save_json(SHORTS_FILE, shorts_queue)
    build_site(tools)

    status_payload = {
        "last_run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "total_tools_live": len(tools),
        "queued_shorts": sum(1 for s in shorts_queue if not s.get("published")),
        "recent_tools": [t["name"] for t in tools[-4:]],
        "schedules": [
            {"task": "US SaaS Research & Directory Build", "cron": "Daily 09:00 AM EST (14:00 UTC)", "status": "ACTIVE"},
            {"task": "XML Sitemap & SEO Metadata Sync", "cron": "Daily 09:02 AM EST (14:02 UTC)", "status": "ACTIVE"},
            {"task": "YouTube Shorts Script Queueing", "cron": "Daily 09:03 AM EST (14:03 UTC)", "status": "ACTIVE"},
            {"task": "Automated Shorts Video Render & Upload", "cron": "Daily 11:00 AM EST (16:00 UTC)", "status": "NEXT PHASE"}
        ]
    }
    save_json(f"{PUBLIC_DIR}/status.json", status_payload)
    print(f"Jarvis built {len(tools)} directory tools and updated status.json.")