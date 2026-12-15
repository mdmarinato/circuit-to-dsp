"""Index pinned third-party drawings outside Git. Never execute or extract ZIP content."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

from PIL import Image

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/handwriting"
ARCHIVE = {
    "file": "circuit1k.zip",
    "url": "https://www.kaggle.com/api/v1/datasets/download/mohammadkawsar/circuit1k?datasetVersionNumber=1",
    "sha256": "cac0a4161d97480d7fcd28cdc9072d1355b559ba864d1be20372673ca94da743",
}


def verified(directory, source, download):
    path = directory / source["file"]
    if not path.exists() and download:
        data = subprocess.check_output(
            [
                "curl",
                "--fail",
                "--silent",
                "--show-error",
                "--location",
                "--proto",
                "=https",
                "--max-filesize",
                "65000000",
                "--max-time",
                "90",
                source["url"],
            ]
        )
    else:
        data = path.read_bytes()
    if sha256(data).hexdigest() != source["sha256"]:
        raise ValueError(f"Unexpected SHA-256 for {path.name}. Check the original version.")
    if not path.exists():
        with path.open("xb") as output:
            output.write(data)
    return data


def annotations(text):
    boxes = []
    for line in text.splitlines():
        category, *coords = line.split()
        x, y, w, h = map(float, coords)
        if not (
            category in ("0", "1", "2", "3", "4", "5")
            and 0 < w <= 1
            and 0 < h <= 1
            and w / 2 <= x <= 1 - w / 2
            and h / 2 <= y <= 1 - h / 2
        ):
            raise ValueError("Invalid normalized circuit annotation.")
        boxes.append([int(category), x, y, w, h])
    if not boxes:
        raise ValueError("Missing circuit annotations.")
    return boxes


def index(directory, download=False):
    entries = []
    seen = set()

    def add(data, **entry):
        digest = sha256(data).hexdigest()
        if digest in seen:
            raise ValueError(f"Repeated image {digest}.")
        seen.add(digest)
        with Image.open(BytesIO(data), formats=["JPEG"]) as image:
            if image.width * image.height > 20_000_000:
                raise ValueError("Image exceeds the inspection limit.")
            entries.append(dict(entry, sha256=digest, size=image.size))
            image.verify()

    reference = json.loads((FIXTURES / "parallel-rlc.json").read_text())
    for source in json.loads((FIXTURES / "sources.json").read_text()):
        name = source["file"]
        add(
            verified(directory, source, download),
            file=name,
            url=source["url"],
            split="development" if name in reference["centers_px"] else "reserved",
        )

    with ZipFile(BytesIO(verified(directory, ARCHIVE, download))) as archive:
        if len(archive.infolist()) != 2000:
            raise ValueError("Expected 1,000 image and annotation pairs.")
        for i in range(1, 1001):
            stem = f"circuits(1k)/circuit{i}"
            add(
                archive.read(stem + ".jpg"),
                file=ARCHIVE["file"],
                url=ARCHIVE["url"],
                member=stem + ".jpg",
                split="development" if i <= 200 else "reserved",
                boxes=annotations(archive.read(stem + ".txt").decode("ascii")),
            )
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--download", action="store_true", help="Fetch missing public originals.")
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    records = index(args.directory, args.download)
    (args.directory / "index.json").write_text(json.dumps(records, indent=2) + "\n")
    print(f"{len(records)} unique images, {sum(len(r.get('boxes', [])) for r in records)} boxes.")


if __name__ == "__main__":
    main()
