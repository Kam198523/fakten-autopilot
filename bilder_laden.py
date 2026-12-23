import os
import time
import requests

from google import genai
from google.genai import errors
from PIL import Image, ImageStat
from io import BytesIO

with open("sprechertext.txt", encoding="utf-8") as datei:
    text = datei.read()

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

prompt = """
Du bist Bildredakteur für einen deutschen
YouTube-Kanal über spannende Wissensfakten.

Lies den folgenden Sprechertext.

Deine Aufgabe:
Finde einen einfachen englischen Suchbegriff
für ein passendes Foto auf Wikimedia Commons.

WICHTIGE REGELN:

1. Verwende möglichst bekannte Begriffe.
2. Suche nach sichtbaren Dingen, nicht nach
   abstrakten wissenschaftlichen Konzepten.
3. Verwende maximal zwei englische Wörter.
4. Bevorzuge Naturfotos, Tiere, Pflanzen,
   Landschaften oder astronomische Aufnahmen.
5. Keine Logos, Zeichnungen oder Symbole.
6. Gib ausschließlich den englischen
   Suchbegriff zurück.

Beispiele:

Pilznetzwerke im Wald -> forest mushrooms
Schwarze Löcher -> galaxy
Kommunikation zwischen Bäumen -> forest trees
Tiefsee -> deep ocean
Bienen -> honey bee
Dinosaurier -> dinosaur fossil

Sprechertext:
""" + text

for versuch in range(5):
    try:
        antwort = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )
        suchbegriff = antwort.text.strip()
        break
    except errors.ServerError as fehler:
        if fehler.code != 503 or versuch == 4:
            raise
        time.sleep(5 * (versuch + 1))

print("Bildsuche:", suchbegriff)

api = "https://commons.wikimedia.org/w/api.php"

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

headers = {
    "User-Agent": "FaktenAutopilot/0.1 (educational video project)"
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

bilder = 0
nachweise = []  
for seite in seiten.values():
    titel = seite.get("title", "").lower()

    unerwuenscht = [
        "logo",
        "logotype",
        "icon",
        "symbol",
        "banner",
        "flag"
    ]

    if any(wort in titel for wort in unerwuenscht):
        print("Unpassendes Bild übersprungen:", titel)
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
            url, headers=headers, timeout=30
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
            print("Zu dunkles Bild übersprungen")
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

    if bilder == 3:
        break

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
        "Bild 1: Automatisch erzeugter "
        "neutraler Hintergrund\n"
        "Quelle: Eigene Erstellung\n"
    )

    bilder = 1

with open("bildnachweise.txt", "w", encoding="utf-8") as datei:
    datei.write("\n".join(nachweise))

print("Bildsuche abgeschlossen!")
