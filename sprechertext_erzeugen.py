import os
import time
from google import genai
from google.genai import errors

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

prompt = """
Du schreibst Sprechertexte für einen deutschen
YouTube-Kanal über spannende Wissensfakten.

Erstelle einen Sprechertext über ein interessantes
Thema aus Wissenschaft, Natur oder Weltall.

Anforderungen:
- 80 bis 100 Wörter
- Spannender Einstieg
- Wissenschaftlich korrekte Informationen
- Kurze, verständliche Sätze
- Gut geeignet für eine deutsche KI-Stimme
- Keine komplizierten Abkürzungen
- Am Ende eine interessante Schlussfrage

Wichtig:
Gib ausschließlich den Sprechertext zurück.
Keine Überschrift, keine Hashtags, keine Erklärungen.
"""

for versuch in range(5):
    try:
        antwort = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        text = antwort.text

        if not text or not text.strip():
            raise ValueError("Gemini hat keinen Text geliefert.")

        with open(
            "sprechertext.txt",
            "w",
            encoding="utf-8"
        ) as datei:
            datei.write(text)

        print("Sprechertext erfolgreich erstellt!")
        break

    except errors.ServerError as fehler:
        if fehler.code != 503 or versuch == 4:
            raise

        print("Google ist ausgelastet. Neuer Versuch...")
        time.sleep(5 * (versuch + 1))
