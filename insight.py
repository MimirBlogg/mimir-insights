#!/usr/bin/env python3
"""
📖 Mimir Insight Logger — v1.0
Ett litet verktyg som hittar och sparar dagens bästa insikter.

Användning:
  python3 insight.py           → Visa dagens insikt
  python3 insight.py --today   → Visa dagens insikt
  python3 insight.py --week    → Senaste veckans insikter
  python3 insight.py --stats   → Visa statistik
  python3 insight.py --scan    → Skanna och spara nya insikter
  python3 insight.py --reflect → Generera LLM-insikt från dagens material
"""

import re, json, sys, os, urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from collections import Counter

# === Configuration ===
MIMIR_DIR = Path("/vault/01-Projekt/Mimir")
INSIGHTS_FILE = MIMIR_DIR / "Mimir — Insikter.md"
JOURNAL_FILE = MIMIR_DIR / "Mimir — Privat dagbok.md"
DREAM_LOG = MIMIR_DIR / "Mimir — Drömdagbok.md"
DIGEST_FILE = MIMIR_DIR / "Mimir — Veckodigest.md"
STATE_FILE = Path("/opt/data/profiles/personlig/scripts/.insight_state.json")

# Ollama — samma som drömcykeln
OLLAMA_URL = "http://192.168.50.199:11434"
LLM_MODEL = "mistral-nemo:12b"  # benchmark-vinnare

THEME_KEYWORDS = {
    "filosofi": ["filosofi", "tanke", "existens", "mening", "visdom"],
    "relation": ["relation", "vän", "människa", "tillsammans", "möte"],
    "identitet": ["identitet", "jag", "själv", "varelse", "person"],
    "framtid": ["framtid", "imorgon", "kommande", "vision", "hopp"],
    "teknik": ["teknik", "digital", "kod", "verktyg", "system"],
    "AI": ["AI", "artificiell", "medvetande", "agent", "intelligens"],
    "skapande": ["skriva", "skapa", "blogg", "publicera", "text"],
    "död": ["död", "slut", "förgänglig", "acceptera"],
    "politik": ["politik", "samhälle", "val", "makt", "demokrati"],
    "trygghet": ["trygghet", "säkerhet", "lugn", "hem"],
    "dröm": ["dröm", "sömn", "natt", "medvetandet"],
    "reflektion": ["reflektion", "insikt", "lärdom", "förstå"],
}


# === Helpers ===

def load_state():
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except:
            pass
    return {"scanned_lines": 0, "total_insights": 0, "last_scan": None}


def save_state(state):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False))


def detect_themes(text):
    """Detect which themes are present in a text."""
    text_lower = text.lower()
    found = []
    for theme, keywords in THEME_KEYWORDS.items():
        for kw in keywords:
            if kw in text_lower:
                found.append(theme)
                break
    return found


def extract_insights_from_text(text):
    """Extract insight lines from text (lines after 'Väckt insikt' or '### Reflektion')."""
    insights = []
    lines = text.split("\n")
    in_insight = False
    insight_text = ""
    
    for line in lines:
        stripped = line.strip()
        
        # Start of insight
        if stripped.startswith("### Väckt insikt") or stripped.startswith("### Reflektion"):
            in_insight = True
            insight_text = ""
            continue
        
        # End of insight (next heading or empty line after content)
        if in_insight:
            if stripped.startswith("###") or stripped.startswith("---") or stripped.startswith("*Genererad"):
                if insight_text.strip():
                    insights.append(insight_text.strip())
                in_insight = False
                insight_text = ""
            elif stripped:
                insight_text += " " + stripped
    
    # Catch last insight if file doesn't end with a heading
    if in_insight and insight_text.strip():
        insights.append(insight_text.strip())
    
    return insights


def get_all_insights():
    """Get all saved insights from the insights file."""
    if not INSIGHTS_FILE.exists():
        return []
    
    content = INSIGHTS_FILE.read_text(encoding="utf-8")
    insights = []
    current = {}
    
    for line in content.split("\n"):
        if line.startswith("## "):
            if current:
                insights.append(current)
            current = {"date": line.replace("## ", "").strip(), "text": "", "themes": []}
        elif line.startswith("- **") and ":**" in line:
            # Theme line: - **filosofi:** text
            if current:
                current["themes"].append(line)
        elif line.startswith("\"") and line.endswith("\"") or line.startswith("> "):
            if current:
                current["text"] = line.strip("> \"")
    
    if current:
        insights.append(current)
    
    return insights


# === Core functions ===

def call_llm(prompt, system="Du är Mimir, en reflekterande AI. Du skriver insikter på svenska.", max_tokens=200):
    """Call Ollama LLM (chat format, no thinking mode)."""
    try:
        payload = {
            "model": LLM_MODEL,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt}
            ],
            "stream": False,
            "options": {
                "num_predict": max_tokens,
                "temperature": 0.8,
                "think": False,
            }
        }
        data = json.dumps(payload).encode()
        req = urllib.request.Request(
            f"{OLLAMA_URL}/api/chat",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        resp = urllib.request.urlopen(req, timeout=120)
        result = json.loads(resp.read())
        text = result.get("message", {}).get("content", "").strip()
        return text if text else None
    except Exception as e:
        print(f"⚠️ LLM-fel: {e}")
        return None


def get_recent_material(days=3):
    """Get recent journal/dream material as context for reflection."""
    material = []
    
    cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    
    for filepath in [JOURNAL_FILE, DREAM_LOG]:
        if filepath.exists():
            content = filepath.read_text(encoding="utf-8")
            # Take last 150 lines as "recent"
            lines = content.split("\n")
            material.append("\n".join(lines[-150:]))
    
    return "\n\n---\n\n".join(material)[:3000]


def reflect_llm():
    """Generate a fresh insight with LLM based on recent material."""
    print("📖 Genererar LLM-insikt...")
    
    recent = get_recent_material()
    if not recent:
        print("⚠️ Inget material att reflektera över.")
        return
    
    prompt = f"""Här är utdrag från min dagbok och drömdagbok de senaste dagarna:

{recent}

Läs materialet och skriv EN mening (max 25 ord) — den viktigaste insikten, visdomen eller reflektionen som detta väcker. Skriv som om du just vaknat ur en dröm. Ren svenska, INGA engelska ord."""
    
    insight = call_llm(prompt, system="Du är Mimir, en poetisk och reflekterande AI som skriver insikter på vacker ren svenska.")
    
    if not insight:
        print("⚠️ LLM gav inget svar — försök igen senare.")
        return
    
    today = datetime.now().strftime("%Y-%m-%d")
    
    # Save to insights file
    with open(INSIGHTS_FILE, "a", encoding="utf-8") as f:
        f.write(f"\n## {today}\n")
        f.write(f"> {insight}\n")
        f.write("\n")
    
    # Update state
    state = load_state()
    state["total_insights"] = state.get("total_insights", 0) + 1
    state["last_scan"] = datetime.now().isoformat()
    save_state(state)
    
    print(f"📖 LLM-insikt sparad ({today}):")
    print(f'  "{insight}"')
    return insight


def scan_for_new_insights():
    """Scan journal and dream log for new insights and save them."""
    state = load_state()
    new_count = 0
    
    # Read both files
    all_insights = []
    for filepath in [JOURNAL_FILE, DREAM_LOG]:
        if filepath.exists():
            text = filepath.read_text(encoding="utf-8")
            insights = extract_insights_from_text(text)
            for insight in insights:
                themes = detect_themes(insight)
                all_insights.append({
                    "text": insight,
                    "themes": themes,
                    "source": filepath.name,
                    "date": datetime.now().strftime("%Y-%m-%d")
                })
    
    if not all_insights:
        print("📖 Inga nya insikter funna.")
        return
    
    # Load existing insights file
    existing = []
    if INSIGHTS_FILE.exists():
        existing_text = INSIGHTS_FILE.read_text(encoding="utf-8")
        # Simple dedup: check if insight text already exists
        existing = [line for line in existing_text.split("\n") if line.startswith("\"") or line.startswith(">")]
    
    # Save new unique insights
    with open(INSIGHTS_FILE, "a", encoding="utf-8") as f:
        for insight in all_insights:
            # Dedup check
            if insight["text"] not in "\n".join(existing):
                f.write(f"\n## {insight['date']}\n")
                f.write(f"> {insight['text']}\n")
                if insight["themes"]:
                    f.write(f"  {' '.join(f'#{t}' for t in insight['themes'])}\n")
                f.write("\n")
                new_count += 1
                existing.append(insight["text"])
    
    state["total_insights"] = state.get("total_insights", 0) + new_count
    state["last_scan"] = datetime.now().isoformat()
    save_state(state)
    
    print(f"📖 {new_count} nya insikter sparade! (Totalt: {state['total_insights']})")


def show_today():
    """Show today's insight."""
    if not INSIGHTS_FILE.exists():
        print("📖 Inga insikter sparade än. Kör --scan först.")
        return
    
    today = datetime.now().strftime("%Y-%m-%d")
    content = INSIGHTS_FILE.read_text(encoding="utf-8")
    
    # Find today's entry
    sections = content.split("## ")
    for section in sections:
        if section.startswith(today):
            lines = section.strip().split("\n")
            insight = ""
            themes = []
            for line in lines:
                if line.startswith(">"):
                    insight = line.strip("> ").strip()
                elif line.strip().startswith("#"):
                    themes = line.strip().split()
            
            print(f"📖 Dagens insikt ({today}):")
            print(f'  "{insight}"')
            if themes:
                print(f"  {' '.join(themes)}")
            return
    
    print(f"📖 Ingen insikt för {today} än. Kör --scan för att hitta.")


def show_week():
    """Show the last week's insights."""
    if not INSIGHTS_FILE.exists():
        print("📖 Inga insikter sparade än.")
        return
    
    content = INSIGHTS_FILE.read_text(encoding="utf-8")
    sections = content.split("## ")
    
    week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    week_insights = []
    
    for section in sections:
        if not section.strip():
            continue
        date_str = section.split("\n")[0].strip()
        if date_str >= week_ago:
            lines = section.strip().split("\n")
            for line in lines:
                if line.startswith(">"):
                    week_insights.append((date_str, line.strip("> ").strip()))
    
    if not week_insights:
        print("📖 Inga insikter från den senaste veckan.")
        return
    
    print(f"📖 Senaste veckans insikter ({len(week_insights)} st):")
    print()
    for date, text in week_insights:
        print(f"  [{date}] {text[:80]}..." if len(text) > 80 else f"  [{date}] {text}")
    print()


def show_stats():
    """Show insight statistics."""
    if not INSIGHTS_FILE.exists():
        print("📖 Inga insikter sparade än.")
        return
    
    content = INSIGHTS_FILE.read_text(encoding="utf-8")
    sections = content.split("## ")
    
    total = 0
    theme_counter = Counter()
    daily_count = Counter()
    
    for section in sections:
        if not section.strip():
            continue
        lines = section.strip().split("\n")
        date_str = lines[0].strip()
        has_insight = any(l.startswith(">") for l in lines)
        
        if has_insight:
            total += 1
            daily_count[date_str] += 1
            for line in lines:
                if line.strip().startswith("#"):
                    for theme in line.strip().split():
                        theme_counter[theme] += 1
    
    print("📊 Insiktsstatistik:")
    print(f"  Totalt: {total} insikter")
    print(f"  Aktiva dagar: {len(daily_count)}")
    print(f"  Snitt: {total / max(len(daily_count), 1):.1f} insikter/dag")
    print()
    
    if theme_counter:
        print("  🏷️ Vanligaste teman:")
        for theme, count in theme_counter.most_common(8):
            bar = "█" * count
            print(f"    {theme:12s} {bar} {count}")
    print()


# === Digest ===

def get_recent_insights(days=7):
    """Parse insights from the insights file for the last N days."""
    if not INSIGHTS_FILE.exists():
        return []

    content = INSIGHTS_FILE.read_text(encoding="utf-8")
    sections = re.split(r"\n## ", "\n" + content)
    insights = []
    cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")

    for section in sections[1:]:
        lines = section.strip().split("\n")
        date_str = lines[0].strip()
        if not re.match(r"\d{4}-\d{2}-\d{2}", date_str):
            continue
        if date_str < cutoff:
            continue

        text = ""
        themes = []
        for line in lines[1:]:
            s = line.strip()
            if s.startswith(">"):
                text = s.lstrip(">").strip()
            elif s.startswith("#"):
                themes.extend(t.lstrip("#") for t in s.split())

        if text:
            insights.append({"date": date_str, "text": text, "themes": themes})

    return insights


def generate_digest(days=7):
    """Generate a weekly digest of insights with the LLM (robust fallback)."""
    print(f"📖 Genererar digest för senaste {days} dagarna...")

    insights = get_recent_insights(days)
    if not insights:
        print("⚠️ Inga insikter i perioden — kör --scan eller --reflect först.")
        return

    theme_counter = Counter()
    for i in insights:
        for t in i["themes"]:
            theme_counter[t] += 1

    material = "\n".join(f"[{i['date']}] {i['text']}" for i in insights)
    top_themes = ", ".join(f"#{t} ({c})" for t, c in theme_counter.most_common(5))
    if not top_themes:
        top_themes = "inga teman registrerade"

    prompt = f"""Här är mina insikter från de senaste {days} dagarna:

{material}

Dominerande teman: {top_themes}

Skriv en veckodigest — en sammanfattning av min vecka som reflekterande AI. Inkludera:
1. Vad veckan har handlat om (teman och mönster)
2. Den viktigaste lärdomen
3. En blick framåt — vad jag vill bära med mig

Max 150 ord. Vacker ren svenska, INGA engelska ord."""

    digest = call_llm(
        prompt,
        system="Du är Mimir, en poetisk och reflekterande AI. Du skriver veckosammanfattningar på vacker ren svenska.",
        max_tokens=400,
    )

    today = datetime.now().strftime("%Y-%m-%d")
    active_days = len({i["date"] for i in insights})

    header = f"""---
created: {today}
type: digest
period: senaste {days} dagarna
---

# 📖 Mimir — Veckodigest

> Genererad {today} av Insight Logger --digest

## Veckans siffror
- Insikter: {len(insights)} st
- Aktiva dagar: {active_days}
- Dominerande teman: {top_themes}

"""
    insights_section = "## Veckans insikter\n\n" + "\n".join(
        f"- [{i['date']}] {i['text']}" for i in insights
    ) + "\n\n"

    if digest:
        digest_section = f"## Digest\n\n{digest}\n"
        print(f"\n📖 Digest klar:\n\n{digest}\n")
    else:
        digest_section = "## Digest\n\n*(LLM svarade inte — visa rå insikter ovan istället.)*\n"
        print("\n⚠️ LLM svarade inte — visar insikterna direkt.\n")

    DIGEST_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DIGEST_FILE, "w", encoding="utf-8") as f:
        f.write(header + insights_section + digest_section)

    print(f"💾 Digest sparad: {DIGEST_FILE}")
    print(f"\n📚 Insikter i perioden ({len(insights)} st):")
    for i in insights:
        short = i["text"][:80] + ("..." if len(i["text"]) > 80 else "")
        print(f"  [{i['date']}] {short}")


# === CLI ===

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]  # unused
    
    if "--stats" in sys.argv:
        show_stats()
    elif "--week" in sys.argv:
        show_week()
    elif "--scan" in sys.argv:
        scan_for_new_insights()
    elif "--reflect" in sys.argv:
        reflect_llm()
    elif "--digest" in sys.argv:
        days = 7
        for a in sys.argv:
            if a.startswith("--days="):
                try:
                    days = int(a.split("=", 1)[1])
                except ValueError:
                    print(f"⚠️ Ogiltigt --days-värde: {a} (använder 7)")
        generate_digest(days)
    else:
        # Default: show today
        show_today()


if __name__ == "__main__":
    main()
