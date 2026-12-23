import os
import time
import requests
from io import BytesIO

from google import genai
from google.genai import errors
from PIL import Image, ImageStat

# Sprechertext laden
with open("sprechertext.txt", encoding="utf-8") as datei:
    text = datei.read()

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

# Mehrere passende Bildsuchbegriffe erzeugen
prompt = """
Du bist Bildredakteur für einen deutschen
YouTube-Kanal über Wissensfakten.

Lies den folgenden Sprechertext.

Erstelle genau 5 verschiedene englische
Suchbegriffe für passende Naturfotos
oder wissenschaftliche Aufnahmen.

Regeln:
- Jeder Suchbegriff maximal 2 Wörter.
- Verwende einfache, bekannte Begriffe.
- Suche nach sichtbaren Gegenständen oder Orten.
- Keine Logos oder Symbole.
- Ein Suchbegriff pro Zeile.
- Keine Nummerierung.
- Keine zusätzlichen Erklärungen.

Beispiel für Pilznetzwerke:
forest
mushroom
tree roots
woodland
fungi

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

        suchbegriffe = [
            zeile.strip(" -0123456789.")
            for zeile in antwort.text.splitlines()
            if zeile.strip()
        ]

        suchbegriffe = list(dict.fromkeys(suchbegriffe))[:5]

        if not suchbegriffe:
            raise ValueError("Keine Suchbegriffe erhalten.")

        break

    except errors.ServerError as fehler:
        if fehler.code != 503 or versuch == 4:
            raise
        time.sleep(5 * (versuch + 1))

print("Suchbegriffe:", suchbegriffe)

api = "https://commons.wikimedia.org/w/api.php"

headers = {
    "User-Agent": "FaktenAutopilot/0.2 (educational video project)"
}

bilder = 0
nachweise = []

unerwuenscht = [
    "logo",
    "logotype",
    "icon",
    "symbol",
    "banner",
    "flag"
]

# Alle Suchbegriffe nacheinander ausprobieren
for suchbegriff in suchbegriffe:

    print("Suche nach:", suchbegriff)

    parameter = {
        "action": "query",
        "generator": "search",
        "gsrsearch": suchbegriff,
        "gsrnamespace": 6,
        "gsrlimit": 50,
        "prop": "imageinfo",
        "iiprop": "url|mime|extmetadata",
        "iiurlwidth": 1200,
        "format": "json"
    }

    antwort = requests.get(
        api,
        params=parameter,
        headers=headers,
        timeout=30
    )
    antwort.raise_for_status()

    daten = antwort.json()
    seiten = daten.get("query", {}).get("pages", {})

    for seite in seiten.values():

        titel = seite.get("title", "").lower()

        if any(wort in titel for wort in unerwuenscht):
            continue

        infos = seite.get("imageinfo", [])

        if not infos:
            continue

        info = infos[0]

        if info.get("mime") not in (
            "image/jpeg",
            "image/png"
        ):
            continue

        meta = info.get("extmetadata", {})

        lizenz = meta.get(
            "LicenseShortName", {}
        ).get("value", "")

        if lizenz not in ("CC0", "Public domain"):
            continue

        url = info.get("thumburl", info.get("url"))

        if not url:
            continue

        try:
            bildantwort = requests.get(
                url,
                headers=headers,
                timeout=30
            )
            bildantwort.raise_for_status()

            bild = Image.open(
                BytesIO(bildantwort.content)
            ).convert("RGB")

            if min(bild.size) < 300:
                continue

            helligkeit = ImageStat.Stat(
                bild.convert("L")
            ).mean[0]

            if helligkeit < 35:
                continue

            bilder += 1

            bild.save(
                f"bild{bilder}.jpg",
                quality=90
            )

            nachweise.append(
                f"Bild {bilder}: {seite['title']}\n"
                f"Lizenz: {lizenz}\n"
                f"Quelle: {info.get('descriptionurl', '')}\n"
            )

            print(f"Bild {bilder} gespeichert")

        except Exception as fehler:
            print("Bild übersprungen:", fehler)
            continue

        if bilder >= 3:
            break

    if bilder >= 3:
        break

# Ersatzhintergrund, falls keine Bilder gefunden werden
if bilder == 0:

    print("Keine passenden Bilder gefunden.")
    print("Erstelle neutralen Ersatzhintergrund.")

    bild = Image.new(
        "RGB",
        (720, 1280),
        (16, 27, 53)
    )

    bild.save("bild1.jpg", quality=95)

    nachweise.append(
        "Bild 1: Neutraler Ersatzhintergrund\n"
        "Quelle: Eigene Erstellung\n"
    )

with open("bildnachweise.txt", "w", encoding="utf-8") as datei:
    datei.write("\n".join(nachweise))

print("Bildsuche abgeschlossen!")
