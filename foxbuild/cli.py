"""Kommandozeile des Fox-Builders."""

from __future__ import annotations

import argparse
import os
import sys

from . import __version__
from .configs import ConfigError, tune_arclight, write_configs, write_eula
from .download import DownloadError, download, sha256_file
from .releases import FLAVORS, ReleaseError, resolve
from .runtime import parse_ram, write_start_scripts

DEFAULT_JAR = "fox.jar"


def build_parser():
    parser = argparse.ArgumentParser(
        prog="foxbuild",
        description=(
            "Setzt einen Fox-Server auf: Arclight-Jar laden, SHA-256 pruefen, "
            "abgestimmte Konfiguration und Startskripte schreiben."
        ),
    )
    parser.add_argument(
        "--version", action="version", version="fox-builder {}".format(__version__)
    )
    parser.add_argument(
        "target",
        nargs="?",
        default="fox",
        help="Zielordner fuer den Server (Standard: fox)",
    )
    parser.add_argument(
        "--ram",
        default="1G",
        help="Heap-Groesse, z. B. 512M, 1G, 2G (Standard: 1G)",
    )
    parser.add_argument(
        "--flavor",
        choices=FLAVORS,
        default="fabric",
        help="Arclight-Variante (Standard: fabric)",
    )
    parser.add_argument(
        "--release",
        default=None,
        help="Release-Tag, sonst das neueste Release mit Pruefsumme",
    )
    parser.add_argument(
        "--jar-name",
        default=DEFAULT_JAR,
        help="Dateiname fuer das Server-Jar (Standard: fox.jar)",
    )
    parser.add_argument(
        "--accept-eula",
        action="store_true",
        help="Mojang-EULA in eula.txt akzeptieren",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Vorhandene Konfigurationsdateien ersetzen",
    )
    parser.add_argument(
        "--skip-download",
        action="store_true",
        help="Vorhandenes Jar behalten und nur pruefen",
    )
    parser.add_argument(
        "--tune-only",
        action="store_true",
        help="Nur arclight.conf nach dem ersten Start anpassen",
    )
    return parser


def _log(message):
    print(message, flush=True)


def _tune_only(args):
    changed = tune_arclight(args.target, log=_log)
    _log("arclight.conf angepasst" if changed else "arclight.conf unveraendert")
    return 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.tune_only:
        return _tune_only(args)

    try:
        ram_mb = parse_ram(args.ram)
    except ValueError as exc:
        _log("Fehler: {}".format(exc))
        return 2

    target = os.path.abspath(args.target)
    os.makedirs(target, exist_ok=True)
    jar_path = os.path.join(target, args.jar_name)

    _log("Zielordner: {}".format(target))

    if args.skip_download:
        if not os.path.isfile(jar_path):
            _log("Fehler: {} fehlt, --skip-download nicht moeglich".format(jar_path))
            return 2
        _log("Jar vorhanden, SHA-256: {}".format(sha256_file(jar_path)))
    else:
        _log("Release aufloesen ({}) ...".format(args.flavor))
        try:
            release = resolve(tag=args.release, flavor=args.flavor)
        except ReleaseError as exc:
            _log("Fehler: {}".format(exc))
            return 1
        _log("  Release: {} ({})".format(release["tag"], release["name"]))
        if release["prerelease"]:
            _log("  Hinweis: dieses Release ist als Vorabversion markiert")
        _log("Lade {} ...".format(release["name"]))
        try:
            download(
                release["url"],
                jar_path,
                expected_sha256=release["sha256"],
                expected_size=release["size"],
                log=_log,
            )
        except DownloadError as exc:
            _log("Fehler: {}".format(exc))
            return 1
        _log("  gespeichert: {}".format(jar_path))

    _log("Konfiguration schreiben ...")
    try:
        write_configs(target, overwrite=args.overwrite, log=_log)
    except ConfigError as exc:
        _log("Fehler: {}".format(exc))
        return 1
    write_eula(target, accept=args.accept_eula, log=_log)

    _log("Startskripte schreiben (Heap {} MB) ...".format(ram_mb))
    try:
        write_start_scripts(target, args.jar_name, ram_mb, log=_log)
    except (ValueError, OSError) as exc:
        _log("Fehler: {}".format(exc))
        return 2

    tune_arclight(target, log=_log)

    _log("")
    _log("Fertig. Starten mit:")
    _log("  cd {} && ./start.sh".format(target))
    if not args.accept_eula:
        _log("")
        _log("Die EULA ist noch offen. Lies https://aka.ms/MinecraftEULA und setze")
        _log("dann eula=true in {}/eula.txt oder starte mit --accept-eula.".format(target))
    _log("")
    _log("Nach dem ersten Start die Arclight-Optimierung anwenden:")
    _log("  python3 -m foxbuild --tune-only {}".format(target))
    return 0


if __name__ == "__main__":
    sys.exit(main())
