import os
import re
import time
import html
import requests

from google import genai
from google.genai import errors

# Sprechertext laden
with open("sprechertext.txt", encoding="utf-8") as datei:
    text = datei.read().strip()

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

prompt = """
Du bist Videoredakteur für den deutschen
Wissenskanal good2know.

Lies den Sprechertext.

Erstelle fünf kurze englische Suchbegriffe
für echte Videoaufnahmen.

Regeln:
- Maximal zwei Wörter pro Suchbegriff.
- Bevorzuge sichtbare Tiere, Orte,
  Naturereignisse oder Gegenstände.
- Keine abstrakten Begriffe.
- Ein Suchbegriff pro Zeile.
- Keine Nummerierung.

Sprechertext:
""" + text

for versuch in range(5):
    try:
        antwort = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        if not antwort.text:
            raise ValueError("Keine Suchbegriffe erhalten.")

        begriffe = [
            zeile.strip(" -0123456789.")
            for zeile in antwort.text.splitlines()
            if zeile.strip()
        ]

        begriffe = list(dict.fromkeys(begriffe))[:5]
        break

    except errors.ServerError as fehler:
        if fehler.code != 503 or versuch == 4:
            raise

        time.sleep(5 * (versuch + 1))

print("Video-Suchbegriffe:", begriffe)

api = "https://commons.wikimedia.org/w/api.php"

headers = {
    "User-Agent": "good2know-FaktenAutopilot/1.0"
}

ergebnisse = []
gesehen = set()

for begriff in begriffe:

    print("Suche Videos:", begriff)

    parameter = {
        "action": "query",
        "generator": "search",
        "gsrsearch": "filetype:video " + begriff,
        "gsrnamespace": 6,
        "gsrlimit": 30,
        "prop": "imageinfo",
        "iiprop": "url|mime|extmetadata",
        "format": "json"
    }

    antwort = requests.get(
        api,
        params=parameter,
        headers=headers,
        timeout=40
    )

    antwort.raise_for_status()

    daten = antwort.json()

    seiten = daten.get("query", {}).get("pages", {})

    for seite in seiten.values():

        infos = seite.get("imageinfo", [])

        if not infos:
            continue

        info = infos[0]

        mime = info.get("mime", "")

        if not mime.startswith("video/"):
            continue

        titel = seite.get("title", "")

        if titel in gesehen:
            continue

        gesehen.add(titel)

        meta = info.get("extmetadata", {})

        def wert(name):
            roh = meta.get(name, {}).get("value", "")
            return html.unescape(
                re.sub(r"<[^>]+>", " ", str(roh))
            ).strip()

        lizenz = wert("LicenseShortName")
        urheber = wert("Artist")
        lizenzlink = wert("LicenseUrl")
        quelle = info.get("descriptionurl", "")

        ergebnisse.append({
            "titel": titel,
            "lizenz": lizenz,
            "urheber": urheber,
            "lizenzlink": lizenzlink,
            "quelle": quelle,
            "mime": mime
        })

        if len(ergebnisse) >= 10:
            break

    if len(ergebnisse) >= 10:
        break

with open(
    "video_fundstellen.txt",
    "w",
    encoding="utf-8"
) as datei:

    if not ergebnisse:
        datei.write(
            "Keine passenden Videoclips gefunden.\n"
        )

    for nummer, video in enumerate(ergebnisse, 1):

        datei.write(
            f"Video {nummer}\n"
            f"Titel: {video['titel']}\n"
            f"Urheber: {video['urheber']}\n"
            f"Lizenz: {video['lizenz']}\n"
            f"Lizenzlink: {video['lizenzlink']}\n"
            f"Quelle: {video['quelle']}\n"
            f"Format: {video['mime']}\n"
            "Prüfstatus: Manuell prüfen\n\n"
        )

print("Videosuche abgeschlossen!")
print("Gefundene Videoclips:", len(ergebnisse))
