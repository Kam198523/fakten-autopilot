import re
import wave

TEXTDATEI = "sprechertext.txt"
AUDIODATEI = "sprecher_cinematic.wav"
UNTERTITELDATEI = "untertitel.srt"

with open(TEXTDATEI, "r", encoding="utf-8") as datei:
    text = datei.read().strip()

woerter = re.findall(r"\S+", text)

if not woerter:
    raise ValueError("Der Sprechertext ist leer.")

with wave.open(AUDIODATEI, "rb") as audio:
    dauer = audio.getnframes() / audio.getframerate()

gruppen = [
    woerter[i:i + 5]
    for i in range(0, len(woerter), 5)
]

def zeitformat(sekunden):
    millisekunden = round(sekunden * 1000)
    stunden, rest = divmod(millisekunden, 3600000)
    minuten, rest = divmod(rest, 60000)
    sekunden, milli = divmod(rest, 1000)

    return (
        f"{stunden:02}:{minuten:02}:"
        f"{sekunden:02},{milli:03}"
    )

gesamtwoerter = len(woerter)
position = 0

with open(UNTERTITELDATEI, "w", encoding="utf-8") as datei:
    for nummer, gruppe in enumerate(gruppen, start=1):
        start = dauer * position / gesamtwoerter
        position += len(gruppe)
        ende = dauer * position / gesamtwoerter

        datei.write(f"{nummer}\n")
        datei.write(
            f"{zeitformat(start)} --> {zeitformat(ende)}\n"
        )
        datei.write(" ".join(gruppe) + "\n\n")

print("Untertitel erfolgreich erstellt!")
