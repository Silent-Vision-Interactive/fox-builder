"""Arclight-Releases ueber die GitHub-API aufloesen.

Arclight liefert pro Release mehrere Jars (fabric, neoforge, forge).
Wir nehmen das passende Asset und die SHA-256 aus dem Release-Eintrag,
damit der Download pruefbar ist.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

API_RELEASES = "https://api.github.com/repos/IzzelAliz/Arclight/releases"
USER_AGENT = "fox-builder"

FLAVORS = ("fabric", "neoforge", "forge")


class ReleaseError(RuntimeError):
    """Release konnte nicht aufgeloest werden."""


def _get_json(url, timeout=30):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/vnd.github+json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        raise ReleaseError(
            "GitHub-API antwortete mit HTTP {} fuer {}".format(exc.code, url)
        ) from exc
    except urllib.error.URLError as exc:
        raise ReleaseError("GitHub-API nicht erreichbar: {}".format(exc.reason)) from exc


def list_releases(limit=10):
    """Neueste Releases, neueste zuerst."""
    data = _get_json("{}?per_page={}".format(API_RELEASES, limit))
    if not isinstance(data, list):
        raise ReleaseError("Unerwartete Antwort der GitHub-API")
    return data


def _asset_for(release, flavor):
    for asset in release.get("assets", []):
        name = asset.get("name", "")
        if name.endswith(".jar") and "-{}-".format(flavor) in name:
            return asset
    return None


def _parse_digest(digest):
    """GitHub liefert 'sha256:<hex>'. None, wenn nicht vorhanden."""
    if not digest:
        return None
    if digest.startswith("sha256:"):
        return digest.split(":", 1)[1].strip().lower()
    return None


def resolve(tag=None, flavor="fabric", limit=10):
    """Liefert das Jar-Asset fuer den gewuenschten Release.

    tag=None nimmt das neueste Release mit passendem Asset.
    Wirft ReleaseError, wenn kein Asset oder keine Pruefsumme vorliegt.
    """
    if flavor not in FLAVORS:
        raise ReleaseError("Unbekannte Variante: {}".format(flavor))

    releases = list_releases(limit=limit)
    if not releases:
        raise ReleaseError("Keine Releases gefunden")

    candidates = releases
    if tag:
        candidates = [r for r in releases if r.get("tag_name") == tag]
        if not candidates:
            raise ReleaseError("Release '{}' nicht gefunden".format(tag))

    for release in candidates:
        asset = _asset_for(release, flavor)
        if asset is None:
            continue
        sha256 = _parse_digest(asset.get("digest"))
        if sha256 is None:
            # Ohne Pruefsumme kein ungeprueftes Jar installieren.
            continue
        return {
            "tag": release.get("tag_name"),
            "prerelease": bool(release.get("prerelease")),
            "published_at": release.get("published_at"),
            "name": asset.get("name"),
            "size": asset.get("size"),
            "url": asset.get("browser_download_url"),
            "sha256": sha256,
        }

    if tag:
        raise ReleaseError(
            "Release '{}' hat kein {} -Jar mit SHA-256-Pruefsumme".format(tag, flavor)
        )
    raise ReleaseError(
        "Kein Release mit {} -Jar und SHA-256-Pruefsumme gefunden".format(flavor)
    )
