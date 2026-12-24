# Riwayat putar buatan untuk foto "Mix lagu" (tools/aeri-lihat.sh): skema sama dengan src/history.rs
import sqlite3
import sys

LAGU = [
    ("x8VYWazR5mE", "夜に駆ける", ["YOASOBI"]),
    ("CwkzK-F0Y00", "紅蓮華", ["LiSA"]),
    ("dQw4w9WgXcQ", "Never Gonna Give You Up", ["Rick Astley"]),
    ("JGwWNGJdvx8", "Shape of You", ["Ed Sheeran"]),
    ("OPf0YbXqDm0", "Uptown Funk", ["Mark Ronson", "Bruno Mars"]),
    ("fJ9rUzIMcZQ", "Bohemian Rhapsody", ["Queen"]),
    ("hTWKbfoikeg", "Smells Like Teen Spirit", ["Nirvana"]),
    ("YQHsXMglC9A", "Hello", ["Adele"]),
    ("9bZkp7q19f0", "Gangnam Style (강남스타일)", ["PSY"]),
]
db = sqlite3.connect(sys.argv[1])
db.executescript("""
CREATE TABLE songs (id TEXT PRIMARY KEY, title TEXT NOT NULL, album_id TEXT, album TEXT, length_ms INTEGER, art TEXT);
CREATE TABLE song_artists (song_id TEXT NOT NULL REFERENCES songs(id) ON DELETE CASCADE, pos INTEGER NOT NULL, artist_id TEXT,
    name TEXT NOT NULL, PRIMARY KEY (song_id, pos));
CREATE TABLE plays (id INTEGER PRIMARY KEY, song_id TEXT NOT NULL REFERENCES songs(id), account TEXT, started_ms INTEGER NOT NULL,
    utc_offset_min INTEGER NOT NULL, heard_ms INTEGER NOT NULL DEFAULT 0, length_ms INTEGER, ended TEXT NOT NULL DEFAULT 'open',
    ended_ms INTEGER, context TEXT, context_id TEXT);
CREATE INDEX plays_started ON plays(started_ms);
CREATE INDEX plays_song ON plays(song_id);
PRAGMA user_version = 1;
""")
for n, (id, judul, penyanyi) in enumerate(reversed(LAGU)):
    db.execute("INSERT INTO songs VALUES (?, ?, NULL, NULL, 200000, ?)", (id, judul, f"https://i.ytimg.com/vi/{id}/hqdefault.jpg"))
    db.executemany("INSERT INTO song_artists VALUES (?, ?, NULL, ?)", [(id, i, p) for i, p in enumerate(penyanyi)])
    db.execute("INSERT INTO plays (song_id, started_ms, utc_offset_min, ended) VALUES (?, ?, 420, 'done')", (id, 1766600000000 + n * 200000))
db.commit()
