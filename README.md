# fox-builder

Setzt einen Minecraft-Server auf, der **Paper-Plugins und Fabric-Mods gleichzeitig** kann.

Paper und Fabric lassen sich offiziell nicht kombinieren. Der Builder nimmt deshalb
[Arclight](https://github.com/IzzelAliz/Arclight) (Fabric-Build): ein Fabric-Server mit
Paper-API, der beides lädt. Arclight ist GPL-3.0 und als Vorabversion markiert — nicht
jede Plugin-/Mod-Kombination funktioniert.

Der Builder lädt das Jar von der offiziellen Release-Quelle, prüft die SHA-256 aus dem
Release-Eintrag, schreibt eine abgestimmte Konfiguration und erzeugt Startskripte für
macOS, Linux und Windows.

## Voraussetzungen

- Python 3.8 oder neuer, keine weiteren Pakete
- Java 25 oder neuer (Arclight verlangt Java 25)
- Netzwerkzugriff auf `api.github.com` und `github.com`

## Benutzung

```sh
python3 -m foxbuild --ram 1G --accept-eula fox
cd fox && ./start.sh
```

Danach einmal die Arclight-Optimierung anwenden, weil Arclight `arclight.conf`
erst beim ersten Start selbst anlegt:

```sh
python3 -m foxbuild --tune-only fox
```

### Optionen

| Option | Bedeutung |
|---|---|
| `target` | Zielordner, Standard `fox` |
| `--ram` | Heap-Größe, Standard `1G`. Unter 512 MB wird abgebrochen. |
| `--flavor` | `fabric` (Standard), `neoforge`, `forge` |
| `--release` | Release-Tag, sonst das neueste Release mit Prüfsumme |
| `--jar-name` | Dateiname des Jars, Standard `fox.jar` |
| `--accept-eula` | Mojang-EULA in `eula.txt` akzeptieren |
| `--overwrite` | vorhandene Konfiguration ersetzen |
| `--skip-download` | vorhandenes Jar behalten und nur prüfen |
| `--tune-only` | nur `arclight.conf` anpassen |

Ohne `--accept-eula` bleibt die EULA offen und der Server startet nicht.

## Was der Builder schreibt

```
fox/
├── fox.jar                     Arclight, SHA-256 geprüft
├── eula.txt
├── server.properties           Sichtweite 4, Simulationsdistanz 3, 8 Spieler
├── bukkit.yml                  halbierte Spawn-Limits
├── spigot.yml                  2 Netty-Threads, kleinere Reichweiten
├── config/paper-global.yml     Chunk-Laderaten, 2 IO-/Worker-Threads
├── config/paper-world-defaults.yml   Chunk-Unload nach 2 s
├── plugins/                    Paper-Plugins hierher
├── mods/                       Fabric-Mods hierher
├── start.sh                    POSIX
└── start.bat                   Windows
```

## Speicherbedarf

Gemessen auf macOS mit Apple M5, Arclight 26.1.2, 43 Fabric-Modulen, ohne Spieler:

| Heap | Prozess (RSS) im Leerlauf | Verhalten |
|---|---|---|
| 256 MB | 447 MB | stürzt unter Last ab (`OutOfMemoryError`) |
| 500 MB | 767 MB | läuft stabil |
| 1 GB | 1043 MB | läuft stabil |

Der Prozess liegt rund 250 bis 300 MB über dem Heap: Metaspace (ca. 105 MB bei 43 Mods),
Code-Cache, Symbole und GC-Strukturen. **500 MB Gesamtprozess sind nicht erreichbar** —
dafür müsste der Heap auf etwa 200 MB schrumpfen, und das reicht nicht zum Starten.

## Tests

```sh
python3 -m unittest discover -s tests
```

## Lizenz

Dieses Repository hat keine Lizenz. Arclight selbst steht unter GPL-3.0; das Jar wird
nicht mitgeliefert, sondern zur Laufzeit von der offiziellen Quelle geladen.
