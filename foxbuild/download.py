"""Jar herunterladen und SHA-256 pruefen."""

from __future__ import annotations

import hashlib
import os
import urllib.error
import urllib.request

from .releases import USER_AGENT

CHUNK = 1024 * 1024


class DownloadError(RuntimeError):
    """Download oder Pruefung fehlgeschlagen."""


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def download(url, dest, expected_sha256=None, expected_size=None, log=None):
    """Laedt url nach dest und prueft Groesse und SHA-256.

    Bei Fehlschlag wird die Datei entfernt und DownloadError geworfen.
    """
    log = log or (lambda message: None)
    tmp = dest + ".part"
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            total = expected_size or int(response.headers.get("Content-Length") or 0)
            done = 0
            with open(tmp, "wb") as handle:
                while True:
                    block = response.read(CHUNK)
                    if not block:
                        break
                    handle.write(block)
                    done += len(block)
                    if total:
                        log("  {:5.1f} %".format(done * 100.0 / total))
    except urllib.error.HTTPError as exc:
        _remove(tmp)
        raise DownloadError("HTTP {} beim Download von {}".format(exc.code, url)) from exc
    except urllib.error.URLError as exc:
        _remove(tmp)
        raise DownloadError("Download fehlgeschlagen: {}".format(exc.reason)) from exc

    if expected_size is not None:
        actual_size = os.path.getsize(tmp)
        if actual_size != expected_size:
            _remove(tmp)
            raise DownloadError(
                "Groesse weicht ab: erwartet {} Byte, geladen {} Byte".format(
                    expected_size, actual_size
                )
            )

    if expected_sha256:
        actual = sha256_file(tmp)
        if actual != expected_sha256.lower():
            _remove(tmp)
            raise DownloadError(
                "SHA-256 weicht ab\n  erwartet: {}\n  erhalten: {}".format(
                    expected_sha256.lower(), actual
                )
            )
        log("  SHA-256 geprueft: {}".format(actual))

    os.replace(tmp, dest)
    return dest


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass
