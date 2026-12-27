# Ragdoll-Katze 🐾

**[Deutsch](#deutsch)** · **[English](#english)**

![Die zwei Katzen geben sich Köpfchen, putzen sich, raufen und schlafen nebeneinander](docs/vorschau.gif)

### [⬇️ Download Ragdoll-Katze.exe](https://github.com/DZElement/ragdoll-katze/releases/latest/download/Ragdoll-Katze.exe)

Windows 10 / 11, 39 MB

---

## Deutsch

Zwei kleine Ragdoll-Katzen, die auf der Windows-Taskleiste leben. Sie laufen herum, putzen sich, spielen miteinander und lassen sich streicheln.

### Loslegen

1. [Ragdoll-Katze.exe](https://github.com/DZElement/ragdoll-katze/releases/latest/download/Ragdoll-Katze.exe) herunterladen oder [selbst bauen](#selbst-bauen).
2. Doppelklick, fertig. Es wird nichts installiert.

Windows warnt beim ersten Start wahrscheinlich, weil das Programm nicht signiert ist: „Weitere Informationen“ und dann „Trotzdem ausführen“. Wer der Datei nicht traut, baut sie selbst aus dem Quellcode.

Zum Beenden mit rechts auf eine Katze klicken und „Beenden“ wählen.

**Voraussetzung:** Windows 10 oder 11, 64 Bit. Getestet ist das Programm bisher nur auf einem Windows-11-PC mit der Taskleiste unten.

### Was man mit ihnen machen kann

| Aktion | Was passiert |
|---|---|
| Mit der Maus streicheln | Sie schnurrt, Herzchen steigen auf |
| Klicken | Pfötchen |
| Doppelklick | Sie wirft sich hin und zeigt den Bauch |
| Ziehen und loslassen | Hochheben und fallen lassen |
| An den Bildschirmrand werfen | Sie stößt sich ab und springt zurück |
| Rechtsklick | Menü mit Leckerli, Napf, Wollknäuel, Laserpointer und mehr |

Im Menü lassen sich die Katzen auch umbenennen, in der Größe ändern, stumm schalten und mit Windows starten. Wer nur eine Katze möchte, schaltet „Zwei Katzen“ aus.

### Was sie miteinander machen

![Köpfchen geben, putzen, raufen, zusammen schlafen](docs/zusammen.png)

Köpfchen geben, sich gegenseitig putzen, raufen, Fangen spielen, sich anschleichen, aus einem Napf fressen und nebeneinander schlafen. Das passiert von allein oder über das Menü „Zusammen“.

### Selbst bauen

Dafür reicht Windows. Der C#-Compiler gehört zum mitgelieferten .NET Framework 4.

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

Das Ergebnis liegt in `dist\Ragdoll-Katze.exe`.

#### Eigene Geräusche

Liegen `miau.wav`, `miau2.wav`, `miau3.wav` oder `schnurren.wav` (PCM-WAV) neben der `.exe`, werden sie statt der eingebauten Töne benutzt.

#### Aussehen oder Bewegungen ändern

Die Katze ist ein 3D-Modell, das mit Blender in Einzelbilder gerendert wird. Nur dafür braucht man Python 3.13 mit `bpy` (getestet mit 5.3.1), `numpy` und `pillow`. Gerendert wurde mit OptiX auf einer NVIDIA-Karte.

1. Farben und Form stehen in `tools/cat.py`, Posen und Bewegungen in `tools/anims.py`.
2. Die betroffenen Bilder in `frames` löschen, denn vorhandene werden übersprungen.
3. `tools\render.ps1 -Python <Pfad zur python.exe>` ausführen. Jeder Durchgang hört nach etwa 9 Minuten auf, also wiederholen, bis alle Bilder da sind. `build.ps1` meldet fehlende.

### Aufbau

| Ordner | Inhalt |
|---|---|
| `src` | Das Programm (`Cat.cs`) und das Symbol |
| `frames` | Gerenderte Einzelbilder |
| `sounds` | Geräusche |
| `tools` | 3D-Modell, Animationen und Tonschnitt |

### Lizenz und Quellen

Code und Bilder stehen unter der [MIT-Lizenz](LICENSE). Für die Geräusche gilt:

| Dateien | Quelle | Lizenz |
|---|---|---|
| `meow*.wav`, `chirp*.wav` | [Felis silvestris catus meows](https://commons.wikimedia.org/wiki/File:Felis_silvestris_catus_meows.ogg) von Tobias Puderer. Geschnitten, gefiltert, in der Lautstärke angepasst, `*b.wav` höher abgespielt | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), auch für die bearbeiteten Fassungen |
| `purr.wav` | [Purring cat bertie](https://commons.wikimedia.org/wiki/File:Purring_cat_bertie.ogg) von jim_mowatt, bearbeitet | gemeinfrei |
| `crunch.wav` | selbst erzeugt | MIT |

---

## English

Two little Ragdoll cats that live on your Windows taskbar. They wander around, groom themselves, play with each other and love being petted.

### Getting started

1. Download [Ragdoll-Katze.exe](https://github.com/DZElement/ragdoll-katze/releases/latest/download/Ragdoll-Katze.exe) or [build it yourself](#build-it-yourself).
2. Double-click it. That's all, nothing gets installed.

Windows will probably show a warning the first time, because the program is not signed: choose "More info", then "Run anyway". If you don't trust the file, build it yourself from the source code.

To quit, right-click a cat and choose "Beenden" (Quit).

**Requirements:** Windows 10 or 11, 64-bit. So far the program has only been tested on one Windows 11 PC with the taskbar at the bottom.

**Language:** The menu is in German only. The most important entries are translated [below](#menu-translations).

### What you can do with them

| Action | What happens |
|---|---|
| Stroke with the mouse | She purrs and little hearts appear |
| Click | She gives you a paw |
| Double-click | She flops over and shows her belly |
| Drag and release | Pick her up and drop her |
| Throw her at the edge of the screen | She pushes off and jumps back |
| Right-click | Menu with treats, food bowl, ball of yarn, laser pointer and more |

From the menu you can also rename the cats, change their size, mute them and start them with Windows. If you only want one cat, turn off "Zwei Katzen" (Two cats).

### What they do together

They bump heads, groom each other, scuffle, play tag, sneak up on each other, eat from the same bowl and sleep side by side. They do this on their own, or you can start it from the "Zusammen" (Together) menu.

### Menu translations

| German | English |
|---|---|
| Leckerli geben | Give a treat |
| Napf füllen | Fill the bowl |
| Wollknäuel holen / wegräumen | Get / put away the ball of yarn |
| Laserpointer an / aus | Laser pointer on / off |
| Herrufen | Call over |
| Pfötchen geben | Give paw |
| Bauch zeigen | Show belly |
| Flitzen lassen | Zoomies |
| Zusammen | Together |
| Zwei Katzen | Two cats |
| Größe | Size |
| Geräusche | Sounds |
| Mit Windows starten | Start with Windows |
| Umbenennen … | Rename … |
| Über die Aufnahmen … | About the recordings … |
| Beenden | Quit |

### Build it yourself

All you need is Windows. The C# compiler comes with the preinstalled .NET Framework 4.

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

The result is `dist\Ragdoll-Katze.exe`.

#### Your own sounds

Put `miau.wav`, `miau2.wav`, `miau3.wav` (meows) or `schnurren.wav` (purr) next to the `.exe` as PCM WAV files, and they replace the built-in sounds.

#### Changing the look or the movements

The cat is a 3D model that Blender renders into single frames. Only for this you need Python 3.13 with `bpy` (tested with 5.3.1), `numpy` and `pillow`. The frames were rendered with OptiX on an NVIDIA card.

1. Colours and shape are in `tools/cat.py`, poses and movements in `tools/anims.py`.
2. Delete the affected images in `frames`, because existing ones are skipped.
3. Run `tools\render.ps1 -Python <path to python.exe>`. Each run stops after about 9 minutes, so repeat it until all images are there. `build.ps1` reports missing ones.

### Folders

| Folder | Contents |
|---|---|
| `src` | The program (`Cat.cs`) and its icon |
| `frames` | Rendered frames |
| `sounds` | Sounds |
| `tools` | 3D model, animations and sound editing |

### License and credits

Code and images are under the [MIT License](LICENSE). For the sounds:

| Files | Source | License |
|---|---|---|
| `meow*.wav`, `chirp*.wav` | [Felis silvestris catus meows](https://commons.wikimedia.org/wiki/File:Felis_silvestris_catus_meows.ogg) by Tobias Puderer. Cut, filtered, volume adjusted, `*b.wav` played at a higher pitch | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), also for the edited versions |
| `purr.wav` | [Purring cat bertie](https://commons.wikimedia.org/wiki/File:Purring_cat_bertie.ogg) by jim_mowatt, edited | public domain |
| `crunch.wav` | made for this project | MIT |
