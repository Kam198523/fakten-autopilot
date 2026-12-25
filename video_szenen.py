import os
import math
import wave
import subprocess


# =====================================
# CINEMATIC MOTION 2.0
# good2know Video-Produzent
# =====================================

AUDIO = "sprecher_cinematic.wav"
AUSGABE = "erstes_video.mp4"

BREITE = 720
HOEHE = 1280
FPS = 25

# Dauer der sanften Bildueberblendung
UEBERGANG = 0.8

# Staerke der Kamerabewegung
ZOOM_FAKTOR = 1.16


# =====================================
# AUDIOLAENGE ERMITTELN
# =====================================

with wave.open(AUDIO, "rb") as datei:
    dauer = (
        datei.getnframes()
        / datei.getframerate()
    )

if dauer <= 0:
    raise ValueError(
        "Die Audiodatei ist leer."
    )

print("Sprechdauer:", round(dauer, 2))


# =====================================
# BILDER LADEN
# =====================================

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
        "Keine Bilder vorhanden."
    )

anzahl = len(bilder)

print("Anzahl Bilder:", anzahl)


# =====================================
# SZENENDAUER BERECHNEN
# =====================================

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


# =====================================
# KAMERABEWEGUNGEN
# =====================================

def bewegung(nummer):

    fortschritt = (
        f"min(on/{max(szenen_frames - 1, 1)},1)"
    )

    if nummer % 3 == 0:

        # Kamerafahrt links nach rechts
        return (
            f"z={ZOOM_FAKTOR}:"
            f"x='(iw-iw/zoom)*{fortschritt}':"
            "y='(ih-ih/zoom)/2'"
        )

    elif nummer % 3 == 1:

        # Langsamer Zoom zur Bildmitte
        return (
            "z='1.02+0.14*"
            f"{fortschritt}':"
            "x='(iw-iw/zoom)/2':"
            "y='(ih-ih/zoom)/2'"
        )

    else:

        # Kamerafahrt rechts nach links
        return (
            f"z={ZOOM_FAKTOR}:"
            f"x='(iw-iw/zoom)*(1-{fortschritt})':"
            "y='(ih-ih/zoom)/2'"
        )


# =====================================
# FFmpeg-FILTER ERSTELLEN
# =====================================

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


# =====================================
# SANFTE UEBERBLENDUNGEN
# =====================================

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
            * (szenen_frames - uebergang_frames)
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


# =====================================
# FFmpeg-BEFEHL ZUSAMMENSTELLEN
# =====================================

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


# =====================================
# VIDEO ERSTELLEN
# =====================================

print("Starte Cinematic Motion 2.0")

subprocess.run(
    befehl,
    check=True
)

print(
    "Cinematic Motion 2.0 erfolgreich!"
)

print(
    "Video gespeichert:",
    AUSGABE
)
