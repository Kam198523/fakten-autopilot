import os
import subprocess
import wave

AUDIO = "sprecher_cinematic.wav"
AUSGABE = "erstes_video.mp4"

with wave.open(AUDIO, "rb") as datei:
    dauer = datei.getnframes() / datei.getframerate()

bilder = [
    datei for datei in (
        "bild1.jpg",
        "bild2.jpg",
        "bild3.jpg"
    )
    if os.path.exists(datei)
]

if not bilder:
    raise RuntimeError("Keine Bilder vorhanden.")

szenendauer = dauer / len(bilder)

filterteile = []

for nummer, bild in enumerate(bilder):
    filterteile.append(
        f"[{nummer}:v]"
        "scale=720:1280:"
        "force_original_aspect_ratio=increase,"
        "crop=720:1280,"
        "setsar=1,"
        "zoompan="
        "z='min(max(zoom,pzoom)+0.0015,1.25)':"
        "x='iw/2-(iw/zoom/2)':"
        "y='ih/2-(ih/zoom/2)':"
        "d=1:s=720x1280:fps=25,"
        f"trim=duration={szenendauer},"
        "setpts=PTS-STARTPTS"
        f"[v{nummer}]"
    )

videoeingaben = "".join(
    f"[v{nummer}]"
    for nummer in range(len(bilder))
)

filterteile.append(
    f"{videoeingaben}concat=n={len(bilder)}:v=1:a=0[v]"
)

befehl = ["ffmpeg", "-y"]

for bild in bilder:
    befehl += [
        "-loop", "1",
        "-framerate", "25",
        "-i", bild
    ]

befehl += [
    "-i", AUDIO,
    "-filter_complex", ";".join(filterteile),
    "-map", "[v]",
    "-map", f"{len(bilder)}:a",
    "-c:v", "libx264",
    "-preset", "veryfast",
    "-crf", "23",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac",
    "-b:a", "192k",
    "-shortest",
    AUSGABE
]

subprocess.run(befehl, check=True)

print("Video mit Szenenwechseln erstellt!")
