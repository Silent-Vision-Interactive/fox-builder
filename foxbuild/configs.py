"""Abgestimmte Konfiguration schreiben.

Die Vorlagen liegen als Dateien unter templates/ und werden unveraendert
kopiert. Arclight erzeugt arclight.conf beim ersten Start selbst; die
Optimierung dafuer setzt tune_arclight() nachtraeglich, damit keine
fremdsprachigen Kommentare ins Repository wandern.
"""

from __future__ import annotations

import os
import re
import shutil

TEMPLATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")

# Dateien, die der Builder schreibt, und ihr Ziel relativ zum Serverordner.
TEMPLATES = (
    ("server.properties", "server.properties"),
    ("bukkit.yml", "bukkit.yml"),
    ("spigot.yml", "spigot.yml"),
    ("config/paper-global.yml", "config/paper-global.yml"),
    ("config/paper-world-defaults.yml", "config/paper-world-defaults.yml"),
)

# Verzeichnisse, die ein Server braucht.
DIRECTORIES = ("plugins", "mods")


class ConfigError(RuntimeError):
    """Konfiguration konnte nicht geschrieben werden."""


def write_configs(target_dir, overwrite=False, log=None):
    """Kopiert die Vorlagen in den Serverordner.

    Vorhandene Dateien bleiben ohne overwrite unangetastet.
    Liefert die Liste der geschriebenen Pfade.
    """
    log = log or (lambda message: None)
    written = []

    for name in DIRECTORIES:
        path = os.path.join(target_dir, name)
        os.makedirs(path, exist_ok=True)

    for source_rel, target_rel in TEMPLATES:
        source = os.path.join(TEMPLATE_DIR, source_rel)
        target = os.path.join(target_dir, target_rel)
        if not os.path.isfile(source):
            raise ConfigError("Vorlage fehlt: {}".format(source_rel))
        if os.path.exists(target) and not overwrite:
            log("  uebersprungen (vorhanden): {}".format(target_rel))
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copyfile(source, target)
        written.append(target_rel)
        log("  geschrieben: {}".format(target_rel))

    return written


def write_eula(target_dir, accept=False, log=None):
    """Schreibt eula.txt. Ohne accept bleibt die EULA offen."""
    log = log or (lambda message: None)
    path = os.path.join(target_dir, "eula.txt")
    value = "true" if accept else "false"
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Mojang EULA: https://aka.ms/MinecraftEULA\n")
        handle.write("eula={}\n".format(value))
    log("  eula.txt: eula={}".format(value))
    return path


def tune_arclight(target_dir, goal_selector_interval=4, log=None):
    """Setzt die Optimierung in einer vorhandenen arclight.conf.

    Die Datei legt Arclight beim ersten Start an. Wir aendern nur den
    Zahlenwert und lassen Kommentare unberuehrt.
    """
    log = log or (lambda message: None)
    path = os.path.join(target_dir, "arclight.conf")
    if not os.path.isfile(path):
        log("  arclight.conf fehlt noch - Optimierung nach dem ersten Start ausfuehren")
        return False

    with open(path, "r", encoding="utf-8") as handle:
        content = handle.read()

    pattern = re.compile(r"(goal-selector-update-interval\s*=\s*)(\d+)")
    if not pattern.search(content):
        log("  goal-selector-update-interval nicht gefunden - unveraendert")
        return False

    new_content = pattern.sub(
        lambda match: "{}{}".format(match.group(1), goal_selector_interval),
        content,
        count=1,
    )
    if new_content == content:
        log("  goal-selector-update-interval bereits {}".format(goal_selector_interval))
        return False

    with open(path, "w", encoding="utf-8") as handle:
        handle.write(new_content)
    log("  goal-selector-update-interval={}".format(goal_selector_interval))
    return True
