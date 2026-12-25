import os
import math
import wave
import subprocess


# ==========================================
# GOOD2KNOW - CINEMATIC PREMIUM 3.0
# ==========================================

AUDIO = "sprecher_cinematic.wav"
AUSGABE = "erstes_video.mp4"

BREITE = 720
HOEHE = 1280
FPS = 25

# Sanfte Szenenueberblendung
UEBERGANG = 1.2

# Dezente Kamerabewegung
ZOOM_MIN = 1.06
ZOOM_MAX = 1.10


# ==========================================
# AUDIOLAENGE
# ==========================================

with wave.open(AUDIO, "rb") as datei:
    dauer = (
        datei.getnframes()
        / datei.getframerate()
    )

if dauer <= 0:
    raise RuntimeError(
        "Die Audiodatei ist leer."
    )


# ==========================================
# BILDER FINDEN
# ==========================================

bilder = [
    datei
    for datei in (
        "bild1.jpg",
        "bild2.jpg",
        "bild3.jpg"
    )
    if os.path.exists(datei)
]

if not bilder:
    raise RuntimeError(
        "Keine Bilder gefunden."
    )

anzahl = len(bilder)

print("Bilder:", anzahl)
print("Sprechdauer:", round(dauer, 2))


# ==========================================
# SZENENDAUER
# ==========================================

gesamt_frames = math.ceil(dauer * FPS)

uebergang_frames = (
    round(UEBERGANG * FPS)
    if anzahl > 1
    else 0
)

szenen_frames = math.ceil(
    (
        gesamt_frames
        + (anzahl - 1) * uebergang_frames
    ) / anzahl
)

szenendauer = szenen_frames / FPS
uebergang = uebergang_frames / FPS

print(
    "Szenendauer:",
    round(szenendauer, 2)
)


# ==========================================
# SANFTE BEWEGUNGSFUNKTION
# ==========================================

def bewegung(nummer):

    # Fortschritt von 0 bis 1
    fortschritt = (
        f"min(on/{max(szenen_frames - 1, 1)},1)"
    )

    # Ease-in / Ease-out
    # Langsamer Start und langsames Ende
    weich = (
        f"(0.5-0.5*cos(PI*{fortschritt}))"
    )

    # Bild 1:
    # Langsame Fahrt von links nach rechts
    if nummer % 3 == 0:

        zoom = ZOOM_MAX

        x = (
            "(iw-iw/zoom)*"
            f"(0.15+0.70*{weich})"
        )

        y = "(ih-ih/zoom)/2"

        return (
            f"z={zoom}:"
            f"x='{x}':"
            f"y='{y}'"
        )

    # Bild 2:
    # Dezenter Zoom zur Bildmitte
    elif nummer % 3 == 1:

        zoom = (
            f"({ZOOM_MIN}+"
            f"0.04*{weich})"
        )

        x = "(iw-iw/zoom)/2"
        y = "(ih-ih/zoom)/2"

        return (
            f"z='{zoom}':"
            f"x='{x}':"
            f"y='{y}'"
        )

    # Bild 3:
    # Fahrt von rechts nach links
    else:

        zoom = ZOOM_MAX

        x = (
            "(iw-iw/zoom)*"
            f"(0.85-0.70*{weich})"
        )

        y = "(ih-ih/zoom)/2"

        return (
            f"z={zoom}:"
            f"x='{x}':"
            f"y='{y}'"
        )


# ==========================================
# VIDEOFILTER ERSTELLEN
# ==========================================

filterteile = []

for nummer, bild in enumerate(bilder):

    kamera = bewegung(nummer)

    filterteile.append(
        f"[{nummer}:v]"
        "scale=900:1600:"
        "force_original_aspect_ratio=increase,"
        "crop=900:1600,"
        "setsar=1,"
        "zoompan="
        f"{kamera}:"
        f"d=1:s={BREITE}x{HOEHE}:fps={FPS},"
        f"trim=end_frame={szenen_frames},"
        "setpts=PTS-STARTPTS,"
        "setsar=1,"
        "format=yuv420p"
        f"[v{nummer}]"
    )


# ==========================================
# WEICHE SZENENUEBERGAENGE
# ==========================================

if anzahl == 1:

    filterteile.append(
        "[v0]null[v]"
    )

else:

    vorher = "v0"

    for nummer in range(1, anzahl):

        ausgabe = (
            "v"
            if nummer == anzahl - 1
            else f"mix{nummer}"
        )

        offset_frames = (
            nummer
            * (
                szenen_frames
                - uebergang_frames
            )
        )

        offset = offset_frames / FPS

        filterteile.append(
            f"[{vorher}][v{nummer}]"
            "xfade=transition=fade:"
            f"duration={uebergang}:"
            f"offset={offset}"
            f"[{ausgabe}]"
        )

        vorher = ausgabe


# ==========================================
# FFMPEG-BEFEHL
# ==========================================

befehl = [
    "ffmpeg",
    "-y"
]

for bild in bilder:

    befehl += [
        "-loop", "1",
        "-framerate", str(FPS),
        "-i", bild
    ]

befehl += [
    "-i", AUDIO,

    "-filter_complex",
    ";".join(filterteile),

    "-map", "[v]",
    "-map", f"{anzahl}:a",

    "-c:v", "libx264",
    "-preset", "veryfast",
    "-crf", "23",

    "-pix_fmt", "yuv420p",

    "-c:a", "aac",
    "-b:a", "192k",

    "-t", str(dauer),

    "-movflags", "+faststart",

    AUSGABE
]


# ==========================================
# VIDEO ERSTELLEN
# ==========================================

print(
    "Starte good2know Cinematic Premium 3.0"
)

subprocess.run(
    befehl,
    check=True
)

print(
    "Video erfolgreich erstellt!"
)
