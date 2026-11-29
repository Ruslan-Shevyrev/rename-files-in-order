import re
import subprocess
from datetime import datetime

try:
    from PIL import Image
except ImportError:
    Image = None

try:
    from imageio_ffmpeg import get_ffmpeg_exe
except ImportError:
    get_ffmpeg_exe = None


def parse_date(value, offset=''):
    if not isinstance(value, str):
        return None
    value = value.strip().strip('\x00')
    value = re.sub(r'^(\d{4}):(\d{2}):(\d{2})', r'\1-\2-\3', value)
    if isinstance(offset, str) and re.fullmatch(r'[+-]\d{2}:\d{2}', offset):
        value += offset
    try:
        return datetime.fromisoformat(value).timestamp()
    except (OSError, OverflowError, ValueError):
        return None


def read_photo_dates(path):
    if Image is None:
        return {}
    try:
        with Image.open(path) as image:
            exif = image.getexif().get_ifd(34665)  # EXIF sub-IFD
            # DateTimeOriginal and DateTimeDigitized with their UTC offsets.
            return {
                'taken': parse_date(exif.get(36867), exif.get(36881, '')),
                'media_created': parse_date(exif.get(36868), exif.get(36882, '')),
            }
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return {}


def read_video_dates(path):
    if get_ffmpeg_exe is None:
        return {}
    try:
        result = subprocess.run(
            [get_ffmpeg_exe(), '-nostdin', '-hide_banner', '-i', str(path),
             '-map_metadata', '0', '-f', 'ffmetadata', 'pipe:1'],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), timeout=8, check=True,
        )
    except (OSError, RuntimeError, subprocess.SubprocessError):
        return {}
    tags = {}
    wanted = {'creation_time', 'com.apple.quicktime.creationdate', 'date_recorded'}
    for line in result.stdout.decode('utf-8', errors='replace').splitlines():
        key, _, value = line.partition('=')
        key = key.casefold()
        if key in wanted:
            tags.setdefault(key, value.partition(r'\;')[0])
    # FFmpeg reports creation_time in the input summary even when the
    # ffmetadata output omits it. Keep the first value (container before stream).
    for match in re.finditer(r'^ +creation_time\s*:[ \t]*(.+)$',
                             result.stderr.decode('utf-8', errors='replace'), re.MULTILINE):
        tags.setdefault('creation_time', match[1].partition(';')[0])
    taken = parse_date(tags.get('com.apple.quicktime.creationdate'))
    if taken is None:
        taken = parse_date(tags.get('date_recorded'))
    return {'taken': taken, 'media_created': parse_date(tags.get('creation_time'))}
