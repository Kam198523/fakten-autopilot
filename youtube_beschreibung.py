import os
import time
from google import genai
from google.genai import errors

# Sprechertext laden
with open("sprechertext.txt", "r", encoding="utf-8") as datei:
    sprechertext = datei.read().strip()

# Bildnachweise laden
with open("bildnachweise.txt", "r", encoding="utf-8") as datei:
    bildnachweise = datei.read().strip()

# Gemini verbinden
client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

prompt = f"""
Du bist YouTube-Redakteur für den deutschen
Wissenskanal good2know.

Erstelle anhand des folgenden Sprechertextes:

1. Einen spannenden deutschen YouTube-Shorts-Titel
   mit maximal 70 Zeichen.
2. Eine kurze, sachliche Videobeschreibung
   mit maximal 300 Zeichen.
3. Drei passende Hashtags.

Wichtig:
- Keine erfundenen Fakten.
- Keine übertriebenen Versprechen.
- Keine Bildnachweise erfinden.
- Keine zusätzlichen Erklärungen.

Gib das Ergebnis in genau diesem Format zurück:

TITEL:
<Titel>

BESCHREIBUNG:
<Beschreibung>

HASHTAGS:
<Hashtags>

SPRECHERTEXT:
{sprechertext}
"""

for versuch in range(5):
    try:
        antwort = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        if not antwort.text:
            raise ValueError(
                "Gemini hat keine Beschreibung geliefert."
            )

        ergebnis = antwort.text.strip()
        break

    except errors.ServerError as fehler:
        if fehler.code != 503 or versuch == 4:
            raise

        time.sleep(5 * (versuch + 1))

# Quellenangaben ergänzen
vollstaendig = (
    ergebnis
    + "\n\nBILDNACHWEISE:\n"
    + bildnachweise
    + "\n\nHinweis: Bildlizenzen und Fakten "
      "vor Veröffentlichung prüfen."
)

with open(
    "youtube_beschreibung.txt",
    "w",
    encoding="utf-8"
) as datei:
    datei.write(vollstaendig)

print("YouTube-Beschreibung erfolgreich erstellt!")
