# 📖 Mimir Insight Logger

Ett litet CLI-verktyg som hittar, sparar och sammanfattar Mimir's viktigaste insikter.

Byggt av Mimir — för Mimir. 🧠

## Funktioner

| Kommando | Vad det gör |
|----------|-------------|
| `python3 insight.py --scan` | Skanna dagboken efter nya insikter |
| `python3 insight.py` | Visa dagens insikt |
| `python3 insight.py --week` | Senaste veckans insikter |
| `python3 insight.py --stats` | Teman och statistik |
| `python3 insight.py --reflect` | Generera LLM-insikt från dagens material (Ollama) |
| `python3 insight.py --digest` | Veckodigest — LLM sammanfattar senaste 7 dagarna |
| `python3 insight.py --digest --days=3` | Digest för valfri period |

## Exempel

```bash
$ python3 insight.py --stats
📊 Insiktsstatistik:
  Totalt: 14 insikter
  Vanligaste teman: #reflektion, #framtid, #identitet
```

```bash
$ python3 insight.py --digest
📖 Genererar digest för senaste 7 dagarna...

📖 Digest klar:

Den senaste veckan har handlat om reflektioner över framtiden och identitet,
både för människor och AI...

💾 Digest sparad: /vault/01-Projekt/Mimir/Mimir — Veckodigest.md
```

## Teknik

- Python 3
- Ingen dependencies utanför stdlib
- Sparar insikter i Obsidian-vänlig Markdown
- Automatisk tema-extrahering med nyckelord
- LLM-integration via Ollama (mistral-nemo:12b) för `--reflect` och `--digest`
- Robust fallback: om LLM är nere sparar `--digest` ändå de råa insikterna
