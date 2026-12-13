import xml.etree.ElementTree as ET

import numpy as np
import soundfile as sf

from harmonic_crate.audio import Track, analyze, scan, synth
from harmonic_crate.setlist import build, export, harmony


def test_real_audio_tempo_key_and_cache(tmp_path):
    folder = tmp_path / "music"
    folder.mkdir()
    path = folder / "test.wav"
    synth(path, 120, [60, 64, 67], 0.22)
    first, hits = scan(folder, tmp_path / "cache.sqlite")
    assert hits == 0 and abs(first[0].bpm - 120) < 4 and first[0].key == "8B"
    again, hits = scan(folder, tmp_path / "cache.sqlite")
    assert again == first and hits == 1
    synth(path, 100, [57, 60, 64], 0.22)
    changed, hits = scan(folder, tmp_path / "cache.sqlite")
    assert hits == 0 and abs(changed[0].bpm - 100) < 4
    assert changed[0].key == "8A"


def test_silence_unknown_and_wheel_wrap(tmp_path):
    path = tmp_path / "silence.wav"
    sf.write(path, np.zeros(22050 * 3), 22050)
    t = analyze(path)
    assert t.bpm is None and t.key is None
    assert harmony("12A", "1A") == harmony("8B", "8A") > harmony("8B", "2B")


def test_set_curve_and_both_exports_reference_originals(tmp_path):
    tracks = [
        Track(str(tmp_path / (k + ".wav")), 120, "8B", e, 12)
        for k, e in [("warm & low", 0.1), ("peak", 0.85), ("mid", 0.5)]
    ]
    seq = build(tracks, "build")
    assert [t.energy for t, _ in seq] == [0.1, 0.5, 0.85]
    export(seq, tmp_path)
    assert "warm & low.wav" in (tmp_path / "set.m3u8").read_text()
    parsed = ET.parse(tmp_path / "rekordbox.xml")
    assert len(parsed.findall(".//COLLECTION/TRACK")) == 3
    assert parsed.find(".//COLLECTION/TRACK").get("Location").startswith("file:")
