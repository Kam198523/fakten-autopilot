import os
from google import genai

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

PROMPT = """
Du bist ein deutschsprachiger KI-Agent für Wissensvideos.

Erstelle eine spannende Idee für ein YouTube Short.

Liefere:
1. Ein interessantes Wissensthema
2. Drei überprüfbare Fakten mit Quellenangaben
3. Einen spannenden Einstieg
4. Einen Sprechertext mit 80 bis 110 Wörtern
5. Vier passende Bildbeschreibungen
6. Einen YouTube-Titel
7. Eine Videobeschreibung
8. Fünf relevante Hashtags

Vermeide erfundene Fakten.
Antworte auf Deutsch.
"""

import time
from google.genai import errors

for versuch in range(5):
    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=PROMPT
        )

        print(response.text)
        with open("videoskript.txt", "w", encoding="utf-8") as datei:
            datei.write(response.text)

        print("Videoskript erfolgreich gespeichert!")
        break

    except errors.ServerError as fehler:
        if fehler.code != 503 or versuch == 4:
            raise

        print("Google ist ausgelastet. Neuer Versuch...")
        time.sleep(5 * (versuch + 1))
