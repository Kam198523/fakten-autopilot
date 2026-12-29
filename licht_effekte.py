import subprocess
import json

EINGABE = "cinematic_ai_test.mp4"
AUSGABE = "cinematic_ai_licht.mp4"

# Videodauer bestimmen
ergebnis = subprocess.run(
    [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json",
        EINGABE
    ],
    capture_output=True,
    text=True,
    check=True
)

dauer = float(
    json.loads(ergebnis.stdout)["format"]["duration"]
)

# Effekte im mittleren Videobereich
start = dauer * 0.25
ende = dauer * 0.75

aktiv = f"between(t\\,{start:.2f}\\,{ende:.2f})"

schrift = (
    "/usr/share/fonts/truetype/dejavu/"
    "DejaVuSans.ttf"
)

filterteile = []

# Blauer Lichtimpuls
filterteile.append(
    "drawtext="
    f"fontfile={schrift}:"
    "text='*':"
    "fontsize=48:"
    "fontcolor=cyan@0.75:"
    "x='(w-80)*(0.5+0.5*sin(t/3))':"
    "y='h*0.35+80*sin(t/2)':"
    f"enable='{aktiv}'"
)

# Goldener Lichtimpuls
filterteile.append(
    "drawtext="
    f"fontfile={schrift}:"
    "text='*':"
    "fontsize=38:"
    "fontcolor=yellow@0.7:"
    "x='(w-80)*(0.5+0.5*cos(t/4))':"
    "y='h*0.60+100*cos(t/3)':"
    f"enable='{aktiv}'"
)

befehl = [
    "ffmpeg",
    "-y",
    "-i", EINGABE,
    "-vf", ",".join(filterteile),
    "-c:v", "libx264",
    "-preset", "veryfast",
    "-crf", "23",
    "-pix_fmt", "yuv420p",
    "-c:a", "copy",
    "-movflags", "+faststart",
    AUSGABE
]

print("Erstelle Cinematic-Lichteffekte...")

subprocess.run(
    befehl,
    check=True
)

print("Video mit Lichteffekten erstellt!")
