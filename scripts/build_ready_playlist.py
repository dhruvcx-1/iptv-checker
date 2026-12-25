import gzip
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

OUT = Path("out")
SOURCE = OUT / "online.m3u"
PLAYLIST = OUT / "playlist.m3u"
GUIDE = OUT / "epg.xml.gz"
PLAIN_GUIDE = OUT / "epg.xml"


def attribute(text, name):
    match = re.search(r'(?:^|\s)' + re.escape(name) + r'="([^"]*)"', text)
    return match.group(1) if match else ""


def read_channels():
    lines = SOURCE.read_text(encoding="utf-8-sig").splitlines()
    entries = []
    pending = None
    for line in lines:
        if line.startswith("#EXTINF:"):
            pending = line
        elif pending is not None and line.strip() and not line.lstrip().startswith("#"):
            url = line.strip()
            entries.append((pending, url))
            pending = None
    seen = set()
    unique = []
    for extinf, url in entries:
        if url not in seen:
            seen.add(url)
            group = attribute(extinf.split(",", 1)[0], "group-title").casefold()
            display = extinf.split(",", 1)[1].strip() if "," in extinf else ""
            unique.append((group, display.casefold(), extinf, url))
    unique.sort(key=lambda item: (item[0], item[1]))
    ids = {attribute(extinf.split(",", 1)[0], "tvg-id") for _, _, extinf, _ in unique}
    ids.discard("")
    return unique, ids


def filtered_guide(ids):
    url = os.environ.get("EPG_URL", "").strip()
    if not url:
        PLAIN_GUIDE.unlink(missing_ok=True)
        GUIDE.unlink(missing_ok=True)
        return False
    request = urllib.request.Request(url, headers={"User-Agent": "iptv-checker-playlist-builder/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read()
    if url.split("?", 1)[0].lower().endswith(".gz") or data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)

    root = ET.fromstring(data)
    matching = {channel.get("id", "") for channel in root.findall("channel") if channel.get("id", "") in ids}
    if matching:
        for channel in list(root.findall("channel")):
            if channel.get("id", "") not in matching:
                root.remove(channel)
        for programme in list(root.findall("programme")):
            if programme.get("channel", "") not in matching:
                root.remove(programme)

    xml_data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    OUT.mkdir(parents=True, exist_ok=True)
    PLAIN_GUIDE.write_bytes(xml_data)
    GUIDE.unlink(missing_ok=True)
    return True


def main():
    if not SOURCE.is_file() or SOURCE.stat().st_size == 0:
        raise RuntimeError("out/online.m3u is missing or empty")
    base = os.environ.get("REPO_RAW_BASE", "").rstrip("/")
    if not base:
        raise RuntimeError("REPO_RAW_BASE is not set")
    channels, ids = read_channels()
    has_guide = filtered_guide(ids)
    header = "#EXTM3U"
    if has_guide:
        guide_url = base + "/out/epg.xml"
        header += ' url-tvg="' + guide_url + '" x-tvg-url="' + guide_url + '"'
    with PLAYLIST.open("w", encoding="utf-8", newline="\n") as output:
        output.write(header + "\n")
        for _, _, extinf, url in channels:
            output.write(extinf + "\n" + url + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Playlist build failed. Check the XMLTV URL and input file.", file=sys.stderr)
        raise SystemExit(1)
