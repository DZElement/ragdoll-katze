# Ragdoll-Katze 🐾

Zwei kleine Ragdoll-Katzen, die auf der Windows-Taskleiste leben. Sie laufen herum, putzen sich, spielen miteinander und lassen sich streicheln.

*Two little Ragdoll cats that live on your Windows taskbar. The program and this page are in German.*

![Die zwei Katzen geben sich Köpfchen, putzen sich, raufen und schlafen nebeneinander](docs/vorschau.gif)

### [⬇️ Ragdoll-Katze.exe herunterladen](https://github.com/DZElement/ragdoll-katze/releases/latest/download/Ragdoll-Katze.exe)

Für Windows 10 und 11, etwa 39 MB, ohne Installation.

## Loslegen

1. [Ragdoll-Katze.exe](https://github.com/DZElement/ragdoll-katze/releases/latest/download/Ragdoll-Katze.exe) herunterladen oder [selbst bauen](#selbst-bauen).
2. Doppelklick, fertig. Es wird nichts installiert.

Windows warnt beim ersten Start wahrscheinlich, weil das Programm nicht signiert ist: „Weitere Informationen“ und dann „Trotzdem ausführen“. Wer der Datei nicht traut, baut sie selbst aus dem Quellcode.

Zum Beenden mit rechts auf eine Katze klicken und „Beenden“ wählen.

**Voraussetzung:** Windows 10 oder 11, 64 Bit. Getestet ist das Programm bisher nur auf einem Windows-11-PC mit der Taskleiste unten.

## Was man mit ihnen machen kann

| Aktion | Was passiert |
|---|---|
| Mit der Maus streicheln | Sie schnurrt, Herzchen steigen auf |
| Klicken | Pfötchen |
| Doppelklick | Sie wirft sich hin und zeigt den Bauch |
| Ziehen und loslassen | Hochheben und fallen lassen |
| An den Bildschirmrand werfen | Sie stößt sich ab und springt zurück |
| Rechtsklick | Menü mit Leckerli, Napf, Wollknäuel, Laserpointer und mehr |

Im Menü lassen sich die Katzen auch umbenennen, in der Größe ändern, stumm schalten und mit Windows starten. Wer nur eine Katze möchte, schaltet „Zwei Katzen“ aus.

## Was sie miteinander machen

![Köpfchen geben, putzen, raufen, zusammen schlafen](docs/zusammen.png)

Köpfchen geben, sich gegenseitig putzen, raufen, Fangen spielen, sich anschleichen, aus einem Napf fressen und nebeneinander schlafen. Das passiert von allein oder über das Menü „Zusammen“.

## Selbst bauen

Dafür reicht Windows. Der C#-Compiler gehört zum mitgelieferten .NET Framework 4.

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

Das Ergebnis liegt in `dist\Ragdoll-Katze.exe`.

### Eigene Geräusche

Liegen `miau.wav`, `miau2.wav`, `miau3.wav` oder `schnurren.wav` (PCM-WAV) neben der `.exe`, werden sie statt der eingebauten Töne benutzt.

### Aussehen oder Bewegungen ändern

Die Katze ist ein 3D-Modell, das mit Blender in Einzelbilder gerendert wird. Nur dafür braucht man Python 3.13 mit `bpy` (getestet mit 5.3.1), `numpy` und `pillow`. Gerendert wurde mit OptiX auf einer NVIDIA-Karte.

1. Farben und Form stehen in `tools/cat.py`, Posen und Bewegungen in `tools/anims.py`.
2. Die betroffenen Bilder in `frames` löschen, denn vorhandene werden übersprungen.
3. `tools\render.ps1 -Python <Pfad zur python.exe>` ausführen. Jeder Durchgang hört nach etwa 9 Minuten auf, also wiederholen, bis alle Bilder da sind. `build.ps1` meldet fehlende.

## Aufbau

| Ordner | Inhalt |
|---|---|
| `src` | Das Programm (`Cat.cs`) und das Symbol |
| `frames` | Gerenderte Einzelbilder |
| `sounds` | Geräusche |
| `tools` | 3D-Modell, Animationen und Tonschnitt |

## Lizenz und Quellen

Code und Bilder stehen unter der [MIT-Lizenz](LICENSE). Für die Geräusche gilt:

| Dateien | Quelle | Lizenz |
|---|---|---|
| `meow*.wav`, `chirp*.wav` | [Felis silvestris catus meows](https://commons.wikimedia.org/wiki/File:Felis_silvestris_catus_meows.ogg) von Tobias Puderer. Geschnitten, gefiltert, in der Lautstärke angepasst, `*b.wav` höher abgespielt | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), auch für die bearbeiteten Fassungen |
| `purr.wav` | [Purring cat bertie](https://commons.wikimedia.org/wiki/File:Purring_cat_bertie.ogg) von jim_mowatt, bearbeitet | gemeinfrei |
| `crunch.wav` | selbst erzeugt | MIT |
