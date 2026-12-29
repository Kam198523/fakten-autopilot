import os
import re
import time
import html
import requests

from io import BytesIO
from google import genai
from google.genai import errors
from PIL import Image, ImageStat, ImageOps


# =====================================
# EINSTELLUNGEN
# =====================================

MAX_BILDER = 3
MAX_SUCHBEGRIFFE = 5
MAX_ERGEBNISSE = 50

API = "https://commons.wikimedia.org/w/api.php"

HEADERS = {
    "User-Agent": (
        "good2know-FaktenAutopilot/1.0 "
        "(personal educational video project)"
    )
}

UNERWUENSCHT = [
    "logo",
    "logotype",
    "icon",
    "symbol",
    "banner",
    "flag",
    "coat of arms",
    "watermark",
    "screenshot",
    "advertisement"
]

ERLAUBTE_LIZENZEN = {
    "CC0",
    "Public domain",
    "CC BY 2.0",
    "CC BY 2.5",
    "CC BY 3.0",
    "CC BY 4.0",
    "CC BY-SA 2.0",
    "CC BY-SA 2.5",
    "CC BY-SA 3.0",
    "CC BY-SA 4.0"
}

BILDER = []
NACHWEISE = []
VERWENDETE_DATEIEN = set()


# =====================================
# HILFSFUNKTIONEN
# =====================================

def metadaten_wert(meta, schluessel):
    return meta.get(
        schluessel, {}
    ).get("value", "")


def html_entfernen(text):
    text = re.sub(r"<[^>]+>", " ", str(text))
    text = html.unescape(text)
    return " ".join(text.split())

def api_abfrage(parameter):

    for versuch in range(5):

        try:
            antwort = requests.get(
                API,
                params=parameter,
                headers=HEADERS,
                timeout=40
            )

            antwort.raise_for_status()

            daten = antwort.json()

            if "error" in daten:

                fehlercode = daten["error"].get(
                    "code", ""
                )

                if fehlercode in (
                    "cirrussearch-too-busy-error",
                    "maxlag"
                ):

                    if versuch < 4:
                        wartezeit = 10 * (versuch + 1)

                        print(
                            "Wikimedia ist ausgelastet."
                        )

                        print(
                            "Neuer Versuch in",
                            wartezeit,
                            "Sekunden."
                        )

                        time.sleep(wartezeit)
                        continue

                raise RuntimeError(
                    str(daten["error"])
                )

            return daten

        except requests.RequestException as fehler:

            if versuch == 4:
                raise

            wartezeit = 10 * (versuch + 1)

            print(
                "Verbindungsproblem:",
                fehler
            )

            time.sleep(wartezeit)

    raise RuntimeError(
        "Wikimedia API nach mehreren "
        "Versuchen nicht erreichbar."
    )



        


# =====================================
# SPRECHERTEXT LADEN
# =====================================

with open(
    "sprechertext.txt",
    "r",
    encoding="utf-8"
) as datei:

    sprechertext = datei.read().strip()

if not sprechertext:
    raise ValueError(
        "Sprechertext ist leer."
    )


# =====================================
# GEMINI INITIALISIEREN
# =====================================

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)


# =====================================
# SUCHBEGRIFFE ERZEUGEN
# =====================================

prompt = """
Du bist Bildredakteur für den deutschen
YouTube-Wissenskanal good2know.

Lies den folgenden Sprechertext.

Erstelle genau fünf verschiedene englische
Suchbegriffe für passende Bilder auf
Wikimedia Commons.

REGELN:

1. Jeder Suchbegriff maximal zwei Wörter.
2. Verwende bekannte englische Begriffe.
3. Bevorzuge sichtbare Gegenstände,
   Tiere, Pflanzen, Orte oder Landschaften.
4. Keine abstrakten wissenschaftlichen Begriffe.
5. Keine Logos oder Symbole.
6. Jeder Suchbegriff in einer eigenen Zeile.
7. Keine Nummerierung.
8. Keine Erklärungen.

BEISPIEL:

Thema: Pilznetzwerke im Wald

forest
mushroom
tree roots
woodland
fungi

SPRECHERTEXT:

""" + sprechertext


for versuch in range(5):

    try:
        antwort = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        if not antwort.text:
            raise ValueError(
                "Gemini hat keine Suchbegriffe geliefert."
            )

        suchbegriffe = []

        for zeile in antwort.text.splitlines():

            begriff = zeile.strip()

            begriff = re.sub(
                r"^\s*[-*\d.)]+\s*",
                "",
                begriff
            )

            begriff = begriff.strip(" \"'")

            if not begriff:
                continue

            if len(begriff.split()) > 2:
                continue

            if begriff not in suchbegriffe:
                suchbegriffe.append(begriff)

        suchbegriffe = suchbegriffe[
            :MAX_SUCHBEGRIFFE
        ]

        if not suchbegriffe:
            raise ValueError(
                "Keine gültigen Suchbegriffe."
            )

        break

    except errors.ServerError as fehler:

        if fehler.code != 503 or versuch == 4:
            raise

        time.sleep(5 * (versuch + 1))


print("KI-Suchbegriffe:", suchbegriffe)


# =====================================
# BILDER SUCHEN
# =====================================

def bilder_suchen(suchbegriff):

    print("Suche nach:", suchbegriff)

    parameter = {
        "action": "query",
        "generator": "search",
        "gsrsearch": (
            "filetype:bitmap " + suchbegriff
        ),
        "gsrnamespace": 6,
        "gsrlimit": MAX_ERGEBNISSE,
        "prop": "imageinfo",
        "iiprop": "url|mime|extmetadata|size",
        "iiurlwidth": 1200,
        "format": "json"
    }

        try:
        daten = api_abfrage(parameter)

    except RuntimeError as fehler:
        if "cirrussearch-too-busy-error" in str(fehler):
            print("Wikimedia ist weiterhin ausgelastet.")
            print("Suchbegriff wird übersprungen:", suchbegriff)
            return

        raise

    seiten = daten.get(
        "query", {}
    ).get("pages", {})

    for seite in seiten.values():

        if len(BILDER) >= MAX_BILDER:
            return

        titel = seite.get(
            "title", ""
        )

        titel_klein = titel.lower()

        if titel in VERWENDETE_DATEIEN:
            continue

        if any(
            wort in titel_klein
            for wort in UNERWUENSCHT
        ):
            continue

        infos = seite.get(
            "imageinfo", []
        )

        if not infos:
            continue

        info = infos[0]

        if info.get("mime") not in (
            "image/jpeg",
            "image/png"
        ):
            continue

        meta = info.get(
            "extmetadata", {}
        )

        lizenz = html_entfernen(
            metadaten_wert(
                meta,
                "LicenseShortName"
            )
        )

        if lizenz not in ERLAUBTE_LIZENZEN:
            continue

        quelle = info.get(
            "descriptionurl", ""
        )

        lizenz_url = html_entfernen(
            metadaten_wert(
                meta,
                "LicenseUrl"
            )
        )

        urheber = html_entfernen(
            metadaten_wert(
                meta,
                "Artist"
            )
        )

        if not urheber:
            urheber = html_entfernen(
                metadaten_wert(
                    meta,
                    "Credit"
                )
            )

        if not urheber:
            urheber = "Nicht eindeutig angegeben"

        # Bilder mit Namensnennung benötigen
        # überprüfbare Quellenangaben.

        if lizenz.startswith("CC BY"):
            if urheber == "Nicht eindeutig angegeben":
                continue

            if not lizenz_url:
                continue

        url = info.get(
            "thumburl"
        ) or info.get("url")

        if not url:
            continue

        try:

            bildantwort = requests.get(
                url,
                headers=HEADERS,
                timeout=40
            )

            bildantwort.raise_for_status()

            bild = Image.open(
                BytesIO(bildantwort.content)
            )

            bild = ImageOps.exif_transpose(
                bild
            ).convert("RGB")

            if min(bild.size) < 300:
                continue

            helligkeit = ImageStat.Stat(
                bild.convert("L")
            ).mean[0]

            if helligkeit < 35:
                continue

            nummer = len(BILDER) + 1

            dateiname = (
                f"bild{nummer}.jpg"
            )

            bild.save(
                dateiname,
                quality=90
            )

            VERWENDETE_DATEIEN.add(
                titel
            )

            BILDER.append(
                dateiname
            )

            nachweis = (
                f"Bild {nummer}\n"
                f"Titel: {titel}\n"
                f"Urheber: {urheber}\n"
                f"Lizenz: {lizenz}\n"
                f"Lizenzlink: {lizenz_url}\n"
                f"Quelle: {quelle}\n"
                f"Bearbeitung: Zuschnitt, "
                f"Zoom und Einbindung ins Video\n"
                f"Prüfstatus: Manuelle "
                f"Lizenzprüfung erforderlich\n"
            )

            NACHWEISE.append(
                nachweis
            )

            print(
                f"Bild {nummer} gespeichert:",
                titel
            )

            print(
                "Lizenz:", lizenz
            )

        except (
            requests.RequestException,
            OSError,
            ValueError
        ) as fehler:

            print(
                "Bild übersprungen:",
                fehler
            )

            continue


# =====================================
# KI-SUCHBEGRIFFE DURCHSUCHEN
# =====================================

for begriff in suchbegriffe:

    if len(BILDER) >= MAX_BILDER:
        break

    bilder_suchen(begriff)


# =====================================
# ERSATZSUCHE
# =====================================

if len(BILDER) < MAX_BILDER:

    print(
        "Starte zusätzliche Bildsuche."
    )

    ersatzbegriffe = [
        "nature",
        "landscape",
        "forest",
        "wildlife",
        "science"
    ]

    for begriff in ersatzbegriffe:

        if len(BILDER) >= MAX_BILDER:
            break

        if begriff in suchbegriffe:
            continue

        bilder_suchen(begriff)


# =====================================
# ERSATZHINTERGRUND
# =====================================

if len(BILDER) == 0:

    print(
        "Keine geeigneten Bilder gefunden."
    )

    print(
        "Erstelle neutralen Ersatzhintergrund."
    )

    bild = Image.new(
        "RGB",
        (720, 1280),
        (16, 27, 53)
    )

    bild.save(
        "bild1.jpg",
        quality=95
    )

    BILDER.append(
        "bild1.jpg"
    )

    NACHWEISE.append(
        "Bild 1\n"
        "Titel: Neutraler Ersatzhintergrund\n"
        "Quelle: Eigene Erstellung\n"
        "Prüfstatus: Nicht veröffentlichen, "
        "passendes Bild fehlt.\n"
    )

    with open(
        "bildstatus.txt",
        "w",
        encoding="utf-8"
    ) as datei:

        datei.write(
            "ERSATZHINTERGRUND"
        )

else:

    with open(
        "bildstatus.txt",
        "w",
        encoding="utf-8"
    ) as datei:

        datei.write(
            "BILDER_GEFUNDEN"
        )


# =====================================
# BILDNACHWEISE SPEICHERN
# =====================================

with open(
    "bildnachweise.txt",
    "w",
    encoding="utf-8"
) as datei:

    datei.write(
        "\n\n".join(NACHWEISE)
    )


# =====================================
# ERGEBNIS
# =====================================

print(
    "Bildsuche abgeschlossen!"
)

print(
    "Anzahl Bilder:",
    len(BILDER)
)

print(
    "Bildstatus:",
    open(
        "bildstatus.txt",
        encoding="utf-8"
    ).read()
)
