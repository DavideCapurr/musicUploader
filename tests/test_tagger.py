"""Round-trip ID3 tags through the tagger."""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

import pytest

pytest.importorskip("mutagen")

from mutagen.id3 import ID3  # noqa: E402

from musicuploader.core.models import Track  # noqa: E402
from musicuploader.core.tagger import apply_tags  # noqa: E402


# ── helpers ─────────────────────────────────────────────────────────


def _silent_mp3_bytes() -> bytes:
    """A 1-frame MPEG-1 layer 3 silent frame — enough for mutagen to sniff."""
    # MPEG1 Layer3 96kbps 44.1kHz mono, padding off, no CRC.
    # Header: 0xFF 0xFB 0x10 0xC4 (rough, but mutagen accepts it as MP3 stream).
    header = b"\xff\xfb\x10\xc4"
    return header + b"\x00" * 32


def _png_bytes() -> bytes:
    """Tiny valid PNG so the APIC frame writer doesn't reject it."""
    sig = b"\x89PNG\r\n\x1a\n"
    ihdr_data = struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)
    ihdr = b"IHDR" + ihdr_data
    ihdr_chunk = struct.pack(">I", len(ihdr_data)) + ihdr + struct.pack(">I", zlib.crc32(ihdr))
    raw = b"\x00\x00"  # filter byte + 1 px
    idat_data = zlib.compress(raw)
    idat = b"IDAT" + idat_data
    idat_chunk = struct.pack(">I", len(idat_data)) + idat + struct.pack(">I", zlib.crc32(idat))
    iend = b"IEND"
    iend_chunk = struct.pack(">I", 0) + iend + struct.pack(">I", zlib.crc32(iend))
    return sig + ihdr_chunk + idat_chunk + iend_chunk


@pytest.fixture
def mp3_file(tmp_path: Path) -> Path:
    p = tmp_path / "track.mp3"
    p.write_bytes(_silent_mp3_bytes())
    return p


@pytest.fixture
def cover_file(tmp_path: Path) -> Path:
    p = tmp_path / "cover.png"
    p.write_bytes(_png_bytes())
    return p


# ── tests ───────────────────────────────────────────────────────────


def test_writes_basic_tags(mp3_file: Path) -> None:
    apply_tags(Track(path=mp3_file, title="Song", artist="Artist", album="Album"))

    tags = ID3(mp3_file)
    assert str(tags["TIT2"]) == "Song"
    assert str(tags["TPE1"]) == "Artist"
    assert str(tags["TALB"]) == "Album"


def test_embeds_cover_art(mp3_file: Path, cover_file: Path) -> None:
    apply_tags(
        Track(
            path=mp3_file,
            title="Song",
            artist="Artist",
            thumbnail_path=cover_file,
        )
    )
    tags = ID3(mp3_file)
    apics = tags.getall("APIC")
    assert len(apics) == 1
    assert apics[0].mime == "image/png"
    assert apics[0].data == cover_file.read_bytes()


def test_does_not_overwrite_existing_tags(mp3_file: Path) -> None:
    # Pre-populate with values the user already has.
    from mutagen.id3 import TIT2, TPE1

    tags = ID3()
    tags.add(TIT2(encoding=3, text="Original Title"))
    tags.add(TPE1(encoding=3, text="Original Artist"))
    tags.save(mp3_file, v2_version=4)

    apply_tags(Track(path=mp3_file, title="New Title", artist="New Artist"))

    tags = ID3(mp3_file)
    assert str(tags["TIT2"]) == "Original Title"
    assert str(tags["TPE1"]) == "Original Artist"


def test_stamps_source_url_in_comment(mp3_file: Path) -> None:
    apply_tags(
        Track(
            path=mp3_file,
            title="Song",
            artist="Artist",
            source_url="https://soundcloud.com/example/track",
        )
    )
    tags = ID3(mp3_file)
    comments = tags.getall("COMM")
    assert any(
        c.desc == "MusicUploaderSource" and "soundcloud.com" in str(c)
        for c in comments
    )


def test_idempotent_source_comment(mp3_file: Path) -> None:
    track = Track(
        path=mp3_file,
        title="Song",
        artist="Artist",
        source_url="https://example.com/x",
    )
    apply_tags(track)
    apply_tags(track)
    tags = ID3(mp3_file)
    matching = [c for c in tags.getall("COMM") if c.desc == "MusicUploaderSource"]
    assert len(matching) == 1
