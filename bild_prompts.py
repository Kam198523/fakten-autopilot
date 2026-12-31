import os
import json
from google import genai

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

thema = "Das geheime Netzwerk der Bäume"

prompt = f"""
Erstelle für ein deutsches YouTube-Short
fünf unterschiedliche Bildbeschreibungen.

Thema: {thema}

Stil:
- Cinematic Science
- Fotorealistisch
- Geheimnisvolle Atmosphäre
- Blaue und goldene Lichtakzente
- Hochformat 9:16
- Keine Schrift oder Logos
- Wissenschaftlich plausible Darstellungen
- Zusammenhängender visueller Stil

Erstelle genau fünf Szenen.

Antworte ausschließlich mit einem JSON-Array
aus fünf englischen Bildbeschreibungen.
"""

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt
)

text = response.text.strip()

if text.startswith("```"):
    text = text.split("\n", 1)[1]
    text = text.rsplit("```", 1)[0].strip()

szenen = json.loads(text)

if not isinstance(szenen, list) or len(szenen) != 5:
    raise ValueError("Es werden genau 5 Szenen benötigt.")

with open("bild_prompts.json", "w", encoding="utf-8") as f:
    json.dump(szenen, f, ensure_ascii=False, indent=2)

print("Fünf Cinematic-Science-Bildbeschreibungen erstellt!")
