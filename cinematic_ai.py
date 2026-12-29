import os
import math
import json
import subprocess

AUDIO = "sprecher.wav"
AUSGABE = "cinematic_ai_test.mp4"

BREITE = 720
HOEHE = 1280
FPS = 25
UEBERGANG = 1.0

# Vorhandene Szenen verwenden
bilder = [
    f"szene{i}.jpg"
    for i in range(1, 6)
    if os.path.exists(f"szene{i}.jpg")
]

if len(bilder) < 4:
    raise RuntimeError(
        "Mindestens szene2.jpg bis szene5.jpg "
        "muessen vorhanden sein."
    )

# Audiolaenge bestimmen
ergebnis = subprocess.run(
    [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json",
        AUDIO
    ],
    capture_output=True,
    text=True,
    check=True
)

dauer = float(
    json.loads(ergebnis.stdout)["format"]["duration"]
)

anzahl = len(bilder)

# Ueberlappungen beruecksichtigen
gesamt_frames = math.ceil(dauer * FPS)
uebergang_frames = round(UEBERGANG * FPS)

szenen_frames = math.ceil(
    (
        gesamt_frames
        + (anzahl - 1) * uebergang_frames
    ) / anzahl
)

szenendauer = szenen_frames / FPS

filterteile = []

for nummer, bild in enumerate(bilder):

    fortschritt = (
        f"min(on/{max(szenen_frames - 1, 1)},1)"
    )

    weich = (
        f"(0.5-0.5*cos(PI*{fortschritt}))"
    )

    # Abwechslungsreiche Kamerabewegungen
    if nummer % 3 == 0:
        zoom = "1.10"
        x = (
            "(iw-iw/zoom)*"
            f"(0.15+0.70*{weich})"
        )
        y = "(ih-ih/zoom)/2"

    elif nummer % 3 == 1:
        zoom = f"(1.02+0.08*{weich})"
        x = "(iw-iw/zoom)/2"
        y = "(ih-ih/zoom)/2"

    else:
        zoom = "1.10"
        x = (
            "(iw-iw/zoom)*"
            f"(0.85-0.70*{weich})"
        )
        y = "(ih-ih/zoom)/2"

    filterteile.append(
        f"[{nummer}:v]"
        "scale=900:1600:"
        "force_original_aspect_ratio=increase,"
        "crop=900:1600,"
        "setsar=1,"
        "zoompan="
        f"z='{zoom}':"
        f"x='{x}':"
        f"y='{y}':"
        f"d=1:s={BREITE}x{HOEHE}:fps={FPS},"
        f"trim=end_frame={szenen_frames},"
        "setpts=PTS-STARTPTS,"
        "setsar=1,"
        "format=yuv420p,"
        "settb=AVTB"
        f"[v{nummer}]"
    )

# =====================================
# WEICHE UEBERBLENDUNGEN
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

        offset = (
            nummer
            * (szenen_frames - uebergang_frames)
            / FPS
        )

        filterteile.append(
            f"[{vorher}][v{nummer}]"
            "xfade=transition=fade:"
            f"duration={UEBERGANG}:"
            f"offset={offset}"
            f"[{ausgabe}]"
        )

        vorher = ausgabe

# FFmpeg-Befehl
befehl = ["ffmpeg", "-y"]

for bild in bilder:
    befehl += [
        "-loop", "1",
        "-framerate", str(FPS),
        "-t", str(szenendauer + 1),
        "-i", bild
    ]

befehl += [
    "-i", AUDIO,
    "-filter_complex", ";".join(filterteile),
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

print("Erstelle Cinematic Science Video...")

subprocess.run(befehl, check=True)

print("Video erfolgreich erstellt:", AUSGABE)
