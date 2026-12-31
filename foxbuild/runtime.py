"""Startskripte und JVM-Flags erzeugen.

Die Flags sind auf kleine Heaps abgestimmt: G1 mit kleinen Regionen,
begrenzter Metaspace, Code-Cache und direkte Puffer. Damit bleibt der
Prozess nur wenige hundert MB ueber dem Heap.
"""

from __future__ import annotations

import os
import re
import stat

# Ab dieser Heap-Groesse lohnt eine groessere G1-Region.
REGION_RULES = (
    (2048, "1M"),
    (8192, "4M"),
    (0, "8M"),
)


class RuntimeError_(RuntimeError):
    """Startskript konnte nicht erzeugt werden."""


def parse_ram(value):
    """'1G', '512M', '1024' -> Megabyte als int."""
    if isinstance(value, int):
        return value
    match = re.fullmatch(r"\s*(\d+)\s*([MmGg])?[Bb]?\s*", str(value))
    if not match:
        raise ValueError("RAM-Angabe nicht lesbar: {}".format(value))
    amount = int(match.group(1))
    unit = (match.group(2) or "M").upper()
    if unit == "G":
        return amount * 1024
    return amount


def jvm_flags(ram_mb):
    """JVM-Flags fuer die gewaehlte Heap-Groesse in Megabyte."""
    if ram_mb < 512:
        raise ValueError(
            "Unter 512 MB Heap startet der Server nicht stabil "
            "(gemessen: 256 MB endet mit OutOfMemoryError)."
        )

    region = "8M"
    for limit, size in REGION_RULES:
        if limit and ram_mb <= limit:
            region = size
            break

    # Metaspace und Code-Cache brauchen unabhaengig vom Heap Platz:
    # gemessen rund 110 MB Metaspace bei 43 Mods.
    metaspace = 256 if ram_mb <= 1024 else 384
    code_cache = 64 if ram_mb <= 1024 else 128
    direct = 64 if ram_mb <= 1024 else 128

    flags = [
        "-XX:+UnlockExperimentalVMOptions",
        "-XX:+UseG1GC",
        "-XX:G1HeapRegionSize={}".format(region),
        "-XX:MaxGCPauseMillis=200",
        "-XX:G1NewSizePercent=30",
        "-XX:G1MaxNewSizePercent=40",
        "-XX:G1ReservePercent=20",
        "-XX:InitiatingHeapOccupancyPercent=15",
        "-XX:G1MixedGCCountTarget=4",
        "-XX:G1MixedGCLiveThresholdPercent=90",
        "-XX:G1RSetUpdatingPauseTimePercent=5",
        "-XX:G1HeapWastePercent=5",
        "-XX:SurvivorRatio=32",
        "-XX:MaxTenuringThreshold=1",
        "-XX:+ParallelRefProcEnabled",
        "-XX:+DisableExplicitGC",
        "-XX:+PerfDisableSharedMem",
        "-XX:+UseStringDeduplication",
        "-XX:+UseCompactObjectHeaders",
        "-XX:MaxMetaspaceSize={}M".format(metaspace),
        "-XX:ReservedCodeCacheSize={}M".format(code_cache),
        "-XX:MaxDirectMemorySize={}M".format(direct),
        "-Xss512k",
    ]
    return flags


def render_start_sh(jar_name, ram_mb):
    flags = jvm_flags(ram_mb)
    joined = " \\\n  ".join(flags)
    return (
        "#!/bin/sh\n"
        "# Erzeugt von fox-builder. RAM aendern: RAM=2G ./start.sh\n"
        'cd "$(dirname "$0")" || exit 1\n'
        'JAVA="${JAVA:-java}"\n'
        'RAM="${RAM:-%dM}"\n'
        'exec "$JAVA" -Xms"$RAM" -Xmx"$RAM" \\\n'
        "  %s \\\n"
        '  -jar "%s" --nogui\n' % (ram_mb, joined, jar_name)
    )


def render_start_bat(jar_name, ram_mb):
    flags = jvm_flags(ram_mb)
    joined = " ^\r\n  ".join(flags)
    return (
        "@echo off\r\n"
        "REM Erzeugt von fox-builder. RAM aendern: set RAM=2G\r\n"
        'cd /d "%~dp0"\r\n'
        'if "%JAVA%"=="" set JAVA=java\r\n'
        'if "%RAM%"=="" set RAM=' + str(ram_mb) + "M\r\n"
        '"%JAVA%" -Xms%RAM% -Xmx%RAM% ^\r\n'
        "  " + joined + " ^\r\n"
        '  -jar "' + jar_name + '" --nogui\r\n'
    )


def write_start_scripts(target_dir, jar_name, ram_mb, log=None):
    """Schreibt start.sh und start.bat, start.sh wird ausfuehrbar."""
    log = log or (lambda message: None)
    sh_path = os.path.join(target_dir, "start.sh")
    bat_path = os.path.join(target_dir, "start.bat")

    with open(sh_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(render_start_sh(jar_name, ram_mb))
    # Der Inhalt enthaelt bereits CRLF, daher newline="" setzen.
    with open(bat_path, "w", encoding="utf-8", newline="") as handle:
        handle.write(render_start_bat(jar_name, ram_mb))

    mode = os.stat(sh_path).st_mode
    os.chmod(sh_path, mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    log("  geschrieben: start.sh")
    log("  geschrieben: start.bat")
    return sh_path, bat_path
