import re
import wave
import subprocess

# =====================================
# GOOD2KNOW - CINEMATIC UNTERTITEL
# =====================================

TEXT = "testtext.txt"
AUDIO = "sprecher.wav"

VIDEO = "cinematic_ai_licht.mp4"
AUSGABE = "cinematic_ai_fertig.mp4"

ASS_DATEI = "cinematic_untertitel.ass"

# Wichtige Begriffe gelb hervorheben
SCHLUESSELWOERTER = {
    "natur",
    "geheimnisse",
    "pilze",
    "pilzfäden",
    "baumwurzeln",
    "netzwerke",
    "mykorrhiza-netzwerke",
    "nährstoffe",
    "wasser",
    "pflanzen",
    "wald",
    "faszinierende",
    "unsichtbaren",
    "verbindungen"
}


# =====================================
# TEXT LADEN
# =====================================

with open(
    TEXT,
    "r",
    encoding="utf-8"
) as datei:

    text = datei.read().strip()

woerter = re.findall(
    r"\S+",
    text
)

if not woerter:
    raise ValueError(
        "Der Sprechertext ist leer."
    )


# =====================================
# AUDIOLAENGE ERMITTELN
# =====================================

with wave.open(
    AUDIO,
    "rb"
) as datei:

    dauer = (
        datei.getnframes()
        / datei.getframerate()
    )


# =====================================
# ZEITFORMAT
# =====================================

def zeitformat(sekunden):

    hundertstel = round(
        sekunden * 100
    )

    stunden, rest = divmod(
        hundertstel,
        360000
    )

    minuten, rest = divmod(
        rest,
        6000
    )

    sekunden, rest = divmod(
        rest,
        100
    )

    return (
        f"{stunden}:"
        f"{minuten:02}:"
        f"{sekunden:02}."
        f"{rest:02}"
    )


# =====================================
# SCHLUESSELWOERTER MARKIEREN
# =====================================

def formatieren(gruppe):

    teile = []

    for wort in gruppe:

        sauber = wort.lower().strip(
            ".,!?;:()"
        )

        wort = (
            wort.replace("\\", "")
                .replace("{", "")
                .replace("}", "")
        )

        if sauber in SCHLUESSELWOERTER:

            # ASS verwendet BGR-Farbcodes.
            # Gelb = &H00FFFF&
            teile.append(
                "{\\c&H00FFFF&}"
                + wort
                + "{\\c&HFFFFFF&}"
            )

        else:
            teile.append(wort)

    return " ".join(teile)


# =====================================
# UNTERTITEL GRUPPIEREN
# =====================================

gruppen = [
    woerter[i:i + 4]
    for i in range(
        0,
        len(woerter),
        4
    )
]


# =====================================
# ASS-DATEI ERSTELLEN
# =====================================

kopf = """[Script Info]
Title: good2know Cinematic Untertitel
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,54,&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,4,1,2,45,45,230,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

gesamt = len(woerter)
position = 0

with open(
    ASS_DATEI,
    "w",
    encoding="utf-8"
) as datei:

    datei.write(kopf)

    for gruppe in gruppen:

        start = (
            dauer * position / gesamt
        )

        position += len(gruppe)

        ende = (
            dauer * position / gesamt
        )

        inhalt = formatieren(
            gruppe
        )

        datei.write(
            "Dialogue: 0,"
            f"{zeitformat(start)},"
            f"{zeitformat(ende)},"
            "Default,,0,0,0,,"
            f"{inhalt}\n"
        )


print(
    "Cinematic Untertitel erstellt!"
)


# =====================================
# UNTERTITEL INS VIDEO EINFUEGEN
# =====================================

befehl = [
    "ffmpeg",
    "-y",

    "-i", VIDEO,

    "-vf",
    f"ass={ASS_DATEI}",

    "-c:v", "libx264",
    "-preset", "veryfast",
    "-crf", "23",

    "-pix_fmt", "yuv420p",

    "-c:a", "copy",

    "-movflags", "+faststart",

    AUSGABE
]

subprocess.run(
    befehl,
    check=True
)

print(
    "Fertiges Video mit Untertiteln:",
    AUSGABE
)
