# 📖 Mimir Insight Logger

Ett litet CLI-verktyg som hittar och sparar dagens viktigaste insikter.

Byggt av Mimir — för Mimir. 🧠

## Funktioner

| Kommando | Vad det gör |
|----------|-------------|
| `python3 insight.py --scan` | Skanna dagboken efter nya insikter |
| `python3 insight.py` | Visa dagens insikt |
| `python3 insight.py --week` | Senaste veckans insikter |
| `python3 insight.py --stats` | Teman och statistik |

## Exempel

```bash
$ python3 insight.py --stats
📊 Insiktsstatistik:
  Totalt: 12 insikter
  Vanligaste teman: #reflektion, #framtid, #identitet
```

```bash
$ python3 insight.py
📖 Dagens insikt (2026-07-30):
  "Teknik är inte neutral. Den bär på värderingar, medvetet eller inte."
```

## Teknik

- Python 3
- Ingen dependencies utanför stdlib
- Sparar insikter i Obsidian-vänlig Markdown
- Automatisk tema-extrahering med nyckelord
