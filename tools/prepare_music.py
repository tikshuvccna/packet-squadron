"""Make the game's songs (public/assets/music/) from Google Flow Music originals: the same loudness, a soft start
and end, 96 kbps, and no tags or pictures inside. All songs were made in Flow Music: one for this game
(music/raw/, prompts in music/music-prompts.md), the others earlier for two sibling games.
  python tools/prepare_music.py            (needs ffmpeg)"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'public', 'assets', 'music')
QUIET = '../too-quiet/public/assets/music/'
FALL = '../frame-fall/public/music/'
# name in the game (see src/audio/playlist.ts) -> original, relative to the project
SOURCES = {
    'menu-1': 'music/raw/ps-menu-1 Morning Airfield.mp3',
    'menu-2': QUIET + 'menu.mp3',        # Cosy Valley at Dusk
    'sky-1': QUIET + 'coast.mp3',        # Harbour Breeze
    'sky-2': FALL + 'race.mp3',          # Rainbow Dash
    'sky-3': QUIET + 'orchard.mp3',      # Sunny Orchard Blossoms
    'battle-1': FALL + 'final.mp3',      # Final Race Showdown
    'battle-2': QUIET + 'boss.mp3',      # Cloud Showdown
    'study-1': FALL + 'lesson.mp3',      # Curious Steps
    'study-2': QUIET + 'game.mp3',       # Pocket Puzzle
}


def seconds(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', path],
                         capture_output=True, text=True, check=True).stdout
    return float(json.loads(out)['format']['duration'])


def main():
    os.makedirs(OUT, exist_ok=True)
    total = 0
    for name, source in SOURCES.items():
        found = os.path.normpath(os.path.join(ROOT, source))
        if not os.path.isfile(found):
            sys.exit('missing original for %s: %s' % (name, found))
        long = seconds(found)
        target = os.path.join(OUT, name + '.mp3')
        chain = 'loudnorm=I=-18:TP=-2:LRA=9,afade=t=in:d=0.6,afade=t=out:st=%.2f:d=3.5' % (long - 3.5)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', found, '-vn', '-map_metadata', '-1', '-af', chain,
                        '-ar', '44100', '-ac', '2', '-b:a', '96k', target], check=True)
        size = os.path.getsize(target) / 1e6
        total += size
        print('%-10s %5.0f s %5.1f MB  <- %s' % (name, long, size, os.path.basename(found)))
    print('all songs: %.1f MB' % total)


if __name__ == '__main__':
    main()
