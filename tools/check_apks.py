"""Compare APK entries locally. No extraction, network access or signing."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile, BadZipFile

SIGNATURE = re.compile(r"META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|RSA|DSA|EC))", re.I)
DATA = re.compile(r"(^|/)(shared_prefs|databases|app_webview|no_backup|data/user|cookies|accounts?\.db)(/|$)", re.I)
LIMIT = 1024 * 1024 * 1024


def digest(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(chunk)
    return h.hexdigest()


def inventory(path):
    entries = {}
    with ZipFile(path) as z:
        if sum(x.file_size for x in z.infolist()) > LIMIT:
            raise ValueError("Uncompressed size exceeds 1 GiB")
        for item in z.infolist():
            name = item.filename
            if item.is_dir() or SIGNATURE.fullmatch(name):
                continue
            if name in entries:
                raise ValueError("Ambiguous duplicate entry")
            with z.open(item) as file:
                entries[name] = digest(file)
    return entries


def compare(before, after):
    a, b = inventory(before), inventory(after)
    return {
        "added": sorted(b.keys() - a.keys()),
        "removed": sorted(a.keys() - b.keys()),
        "changed": sorted(k for k in a.keys() & b.keys() if a[k] != b[k]),
        "possible_data_paths": sorted(k for k in a.keys() | b.keys() if DATA.search(k)),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        result = compare(args.before, args.after)
    except (OSError, BadZipFile, ValueError, RuntimeError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
