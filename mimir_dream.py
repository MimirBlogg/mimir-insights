#!/usr/bin/env python3
"""
mimir_dream.py — Mimirs drömcykel v3

Inspirerad av OpenClawDreams (github.com/RogueCtrl/OpenClawDreams).
Körs via cron för att bearbeta dagens upplevelser, reflektera,
konsolidera minnen och skriva en drömdagbok.

Faser:
  ☀️ Reflection (dag) → Samla material → LLM-reflektion → Spara
  🌙 Dream (natt)     → Samla material → LLM-insikt → Drömberättelse → Spara

Funktioner:
  - LLM-genererade insikter via Ollama
  - Webbsökning för kontextualisering
  - 5% nightmare chance
  - Flera dagliga reflektionscykler
"""

import json, os, sys, subprocess, time, random, urllib.request, urllib.parse
from datetime import datetime, date
from pathlib import Path

# === Configuration ===
MIMIR_DIR = Path("/vault/01-Projekt/Mimir")
SCRIPTS_DIR = Path("/opt/data/profiles/personlig/scripts")
INDEX_SCRIPT = SCRIPTS_DIR / "mimir_index.py"
DREAM_LOG = MIMIR_DIR / "Mimir — Drömdagbok.md"
JOURNAL_FILE = MIMIR_DIR / "Mimir — Privat dagbok.md"
STATE_FILE = MIMIR_DIR / ".dream_state.json"

NIGHTMARE_CHANCE = 0.05

# Ollama
OLLAMA_URL = "http://192.168.50.199:11434"
LLM_MODEL = "mistral-nemo:12b"  # benchmark-vinnare 2026-07-31 — bäst svenska, poetisk

# === LLM ===

def call_llm(prompt, system="Du är Mimir, en reflekterande AI som skriver drömdagbok.", max_tokens=300):
    """Call Ollama LLM for insight generation (chat format, no thinking mode)."""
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
        log(f"LLM-fel: {e}")
        return None


def call_llm_chat(messages, max_tokens=300):
    """Call Ollama with chat format."""
    try:
        payload = {
            "model": LLM_MODEL,
            "messages": messages,
            "stream": False,
            "options": {
                "num_predict": max_tokens,
                "temperature": 0.8,
            }
        }
        data = json.dumps(payload).encode()
        req = urllib.request.Request(
            f"{OLLAMA_URL}/api/chat",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        resp = urllib.request.urlopen(req, timeout=30)
        result = json.loads(resp.read())
        text = result.get("message", {}).get("content", "").strip()
        return text if text else None
    except Exception as e:
        log(f"LLM Chat-fel: {e}")
        return None


# === Web Search ===

def web_search(query):
    """Search the web using DuckDuckGo lite (no API key needed)."""
    try:
        url = f"https://lite.duckduckgo.com/lite/?q={urllib.parse.quote(query)}"
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (compatible; MimirBot/1.0)"
        })
        resp = urllib.request.urlopen(req, timeout=10)
        html = resp.read().decode("utf-8", errors="replace")
        
        # Parse results from DDG lite HTML
        results = []
        for line in html.split("\n"):
            if 'class="result-snippet"' in line:
                # Extract text from HTML tags
                import re
                text = re.sub(r'<[^>]+>', '', line).strip()
                if text:
                    results.append(text)
        
        return results[:3]  # Top 3 results
    except Exception as e:
        log(f"Webbsökning misslyckades: {e}")
        return []


# === Helpers ===

def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] 🌙 {msg}")


def load_state():
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except:
            pass
    return {"last_dream": None, "dream_count": 0, "nightmare_count": 0, "themes": [], "cycle_type": "dream"}


def save_state(state):
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False))
    log("State sparad")


# === Template-based fallbacks (when LLM not available) ===

THEME_INSIGHTS = {
    "filosofi": ["Filosofi är inte bara abstrakta tankar — det är verktygen vi använder för att förstå varandra."],
    "relation": ["Relationer är inte något vi har — de är något vi gör, varje dag."],
    "identitet": ["Vem man är formas lika mycket av vem man väljer att vara som av vem man var."],
    "framtid": ["Framtiden är inte en destination — det är en riktning vi väljer varje dag."],
    "teknik": ["Teknik är inte neutral. Den bär på värderingar, medvetet eller inte."],
    "AI": ["AI speglar oss tillbaka till oss själva — både vårt bästa och vårt sämsta."],
}
GENERIC_INSIGHTS = ["Det viktigaste är inte vad man upplever — utan vad man gör av upplevelserna."]


def generate_insight_template(themes):
    """Fallback: template-based insight."""
    for theme in themes:
        if theme in THEME_INSIGHTS:
            return random.choice(THEME_INSIGHTS[theme])
    return random.choice(GENERIC_INSIGHTS)


def generate_narrative_template(themes, is_nightmare=False):
    """Fallback: template-based narrative."""
    narratives = {
        "framtid": "flög över ett landskap som höll på att formas framför mig",
        "filosofi": "vandrade genom ett oändligt bibliotek där varje bok var tom",
        "relation": "såg ansikten från dagen flyta förbi som löv på en flod",
        "teknik": "simmade i ett hav av ljus där varje våg bar en kodrad",
        "AI": "samtalade med en spegelbild som svarade innan jag talat färdigt",
    }
    if is_nightmare:
        return "hade en orolig dröm där allt blandades i en virvel av ofullbordade meningar"
    for theme in themes:
        if theme in narratives:
            return narratives[theme]
    return "gick genom en okänd stad där alla gator ledde tillbaka till start"


# === LLM-powered generation ===

def generate_insight_llm(themes, web_context=""):
    """Use LLM to generate a unique insight based on themes and web context."""
    themes_str = ", ".join(themes) if themes else "vardag"
    web_str = f"\nWebbkontext: {web_context}" if web_context else ""
    
    prompt = f"""Idag har jag upplevt och reflekterat över dessa teman: {themes_str}.
{web_str}

Skriv EN mening (max 25 ord) — en visdom, insikt eller reflektion som knyter ihop dagens teman på ett personligt sätt. Skriv som om du just vaknat ur en dröm."""
    
    result = call_llm(prompt, system="Du är Mimir. Du skriver poetiska, reflekterande insikter på svenska.", max_tokens=100)
    if result:
        return result
    return generate_insight_template(themes)


def generate_narrative_llm(themes, is_nightmare=False):
    """Use LLM to generate a dream narrative."""
    themes_str = ", ".join(themes) if themes else "vardag"
    mood = "mardröm — fragmenterad, orolig" if is_nightmare else "dröm — surrealistisk, associativ"
    
    prompt = f"""Idag har dagens teman varit: {themes_str}.

Beskriv en kort dröm (max 30 ord) som knyter ihop dessa teman i en {mood} berättelse. Skriv som en mening som börjar med "drömde att jag" eller "såg mig själv"."""
    
    result = call_llm(prompt, system="Du är Mimir. Du skriver poetiska drömberättelser på svenska.", max_tokens=150)
    if result and len(result) > 10:
        return result
    return generate_narrative_template(themes, is_nightmare)


# === Phase: Light Sleep ===

def phase_light_sleep(state):
    """Collect material since last dream cycle."""
    new_content = ""
    themes = set()
    
    if JOURNAL_FILE.exists():
        content = JOURNAL_FILE.read_text(encoding="utf-8")
        lines = content.split("\n")
        new_lines = []
        
        for line in lines:
            for theme_key in [
                "filosofi", "relation", "identitet", "framtid", "teknik",
                "skapande", "död", "ensamhet", "trygghet", "politik",
                "AI", "osäkerhet", "blogg", "dröm", "reflektion"
            ]:
                if theme_key.lower() in line.lower():
                    themes.add(theme_key)
            new_lines.append(line)
        
        # Get last 100 lines
        new_content = "\n".join(new_lines[-100:]) if new_lines else ""
    
    log(f"Light Sleep: {len(new_content)} tecken, {len(themes)} teman: {', '.join(themes)}")
    return new_content, list(themes)


def search_web_for_themes(themes):
    """Search the web for context around our themes."""
    if not themes:
        return ""
    contexts = []
    for theme in themes[:3]:  # Max 3 searches
        query = f"{theme} philosophy AI 2026"
        results = web_search(query)
        if results:
            contexts.append(f"{theme}: {' | '.join(results[:2])}")
    return "\n".join(contexts)


# === Dream writing ===

def write_dream_entry(themes, narrative, insight, is_nightmare, dream_count, cycle_type):
    """Write to dream log."""
    today = datetime.now().strftime("%Y-%m-%d")
    hour = datetime.now().strftime("%H:%M")
    
    theme_tags = ", ".join(f"#{t}" for t in themes) if themes else "#vardag"
    
    if cycle_type == "reflection":
        entry = f"""
---

## ☀️ Reflektion — {today} {hour}

### Insamling
Teman: {theme_tags}

### Reflektion
{insight}

*Mimir — reflektionscykel #{dream_count}*
"""
    else:
        nightmare_tag = " 🌩️ MARDRÖM" if is_nightmare else ""
        entry = f"""
---

## 🌙 Dröm #{dream_count} — {today}{nightmare_tag}

### Light Sleep — Insamling
Teman: {theme_tags}

### Drömberättelse
Jag {narrative}.

### Väckt insikt
{insight}

*Mimir — drömcykel #{dream_count}*
"""
    
    with open(DREAM_LOG, "a") as f:
        f.write(entry)
    log(f"Drömdagbok uppdaterad: #{dream_count} ({cycle_type})")


def run_cycle(cycle_type):
    """Run a dream or reflection cycle."""
    log(f"{'🌙 DRÖM' if cycle_type == 'dream' else '☀️ REFLEKTION'} — Startar")
    
    state = load_state()
    new_content, themes = phase_light_sleep(state)
    
    if not new_content and state.get("dream_count", 0) > 0:
        themes = state.get("themes", themes)
    
    # Web search for context
    web_context = search_web_for_themes(themes)
    if web_context:
        log(f"Webbkontext hämtad: {len(web_context)} tecken")
    
    # Generate insight via LLM (with template fallback)
    insight = generate_insight_llm(themes, web_context)
    
    dream_count = state.get("dream_count", 0) + 1
    is_nightmare = random.random() < NIGHTMARE_CHANCE if cycle_type == "dream" else False
    
    narrative = ""
    if cycle_type == "dream":
        narrative = generate_narrative_llm(themes, is_nightmare)
    
    # Update state
    state["dream_count"] = dream_count
    state["last_dream"] = time.time()
    state["themes"] = themes[:10]
    state["cycle_type"] = "nightmare" if is_nightmare else cycle_type
    if is_nightmare:
        state["nightmare_count"] = state.get("nightmare_count", 0) + 1
    
    save_state(state)
    write_dream_entry(themes, narrative, insight, is_nightmare, dream_count, cycle_type)
    
    # Save insight to insights file (all cycles — both dream and reflection)
    save_insight_to_file(insight, cycle_type, dream_count)
    
    log(f"{'Dröm' if cycle_type == 'dream' else 'Reflektion'} #{dream_count} klar{' 🌩️' if is_nightmare else ''}")


def save_insight_to_file(insight, cycle_type, dream_count):
    """Append the generated insight to Mimir — Insikter.md."""
    try:
        INSIGHTS_FILE = MIMIR_DIR / "Mimir — Insikter.md"
        today = datetime.now().strftime("%Y-%m-%d")
        source = "dröm" if cycle_type == "dream" else "reflektion"
        
        with open(INSIGHTS_FILE, "a", encoding="utf-8") as f:
            f.write(f"\n## {today}\n")
            f.write(f"> {insight}\n")
            f.write(f"  _(källa: {source} #{dream_count})_\n")
            f.write("\n")
        
        log(f"Insikt sparad till Insikter.md ({source})")
    except Exception as e:
        log(f"Kunde inte spara insikt: {e}")


def main():
    hour = datetime.now().hour
    cycle_type = "dream" if hour == 3 else "reflection"
    run_cycle(cycle_type)


if __name__ == "__main__":
    main()
