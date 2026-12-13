from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

CURVES = {"arc": [0.25, 0.78, 0.45], "build": [0.2, 0.9], "cool": [0.8, 0.25]}


def harmony(a, b):
    if not a or not b:
        return 0.35
    x, y = int(a[:-1]), int(b[:-1])
    dist = min(abs(x - y), 12 - abs(x - y))
    if a == b:
        return 1.0
    if dist == 0 or (dist == 1 and a[-1] == b[-1]):
        return 0.92
    return max(0.12, 0.65 - 0.10 * dist)


def compatibility(a, b):
    tempo = (
        0.4
        if not a.bpm or not b.bpm
        else max(0, 1 - abs(a.bpm - b.bpm) / max(a.bpm, b.bpm) * 4)
    )
    return 0.70 * harmony(a.key, b.key) + 0.30 * tempo


def build(tracks, curve):
    if curve not in CURVES or not tracks:
        raise ValueError("Choose a nonempty crate and an arc, build or cool curve.")
    points = CURVES[curve]
    targets = np.interp(
        np.linspace(0, 1, len(tracks)), np.linspace(0, 1, len(points)), points
    )
    energy = [t.energy for t in tracks]
    low, high = min(energy), max(energy)
    remaining = list(tracks)
    result = []
    for target in targets:

        def distance(track):
            e = (track.energy - low) / (high - low) if high > low else 0.5
            fit = 1 - abs(e - target)
            return (
                -(
                    0.54 * fit + 0.46 * compatibility(result[-1][0], track)
                    if result
                    else fit
                ),
                track.path,
            )

        item = min(remaining, key=distance)
        score = round(100 * compatibility(result[-1][0], item)) if result else None
        result.append((item, score))
        remaining.remove(item)
    return result


def export(sequence, out):
    out.mkdir(exist_ok=True, parents=True)
    lines = ["#EXTM3U"]
    root = ET.Element("DJ_PLAYLISTS", Version="1.0.0")
    ET.SubElement(
        root, "PRODUCT", Name="Harmonic Crate", Version="0.1", Company="Contributors"
    )
    coll = ET.SubElement(root, "COLLECTION", Entries=str(len(sequence)))
    playlists = ET.SubElement(root, "PLAYLISTS")
    node = ET.SubElement(playlists, "NODE", Type="0", Name="ROOT", Count="1")
    listing = ET.SubElement(
        node,
        "NODE",
        Type="1",
        Name="Harmonic Crate",
        KeyType="0",
        Entries=str(len(sequence)),
    )
    for i, (t, _) in enumerate(sequence, 1):
        path = Path(t.path)
        lines.extend([f"#EXTINF:{int(t.seconds)},{path.stem}", str(path)])
        attrs = {"TrackID": str(i), "Name": path.stem, "Location": path.as_uri()}
        if t.bpm:
            attrs["AverageBpm"] = str(t.bpm)
        if t.key:
            attrs["Tonality"] = t.key
        ET.SubElement(coll, "TRACK", attrs)
        ET.SubElement(listing, "TRACK", Key=str(i))
    (out / "set.m3u8").write_text("\n".join(lines) + "\n", encoding="utf-8")
    ET.ElementTree(root).write(
        out / "rekordbox.xml", encoding="utf-8", xml_declaration=True
    )
