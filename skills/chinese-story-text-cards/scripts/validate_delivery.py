"""Validate story-card delivery structure; no OCR or image modifications."""
import argparse
import json
import re
import struct
from pathlib import Path

DOCS = {
    "00_图片顺序.md",
    "00_章节文案.md",
    "00_生成提示词.md",
    "00_验收说明.md",
}


def png_size(path):
    with path.open("rb") as stream:
        header = stream.read(24)
    if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError("invalid PNG header")
    return struct.unpack(">II", header[16:24])


def validate(directory, expected_count=None, size=None):
    directory = Path(directory)
    issues = []
    if not directory.is_dir():
        return {"ok": False, "issues": ["Delivery directory does not exist."]}
    actual_docs = {
        path.relative_to(directory).as_posix()
        for path in directory.rglob("*")
        if path.is_file() and path.suffix.lower() == ".md"
    }
    if actual_docs != DOCS:
        issues.append(
            "Markdown documents differ: missing="
            + str(sorted(DOCS - actual_docs))
            + ", extra="
            + str(sorted(actual_docs - DOCS))
        )
    text_by_doc = {}
    for name in DOCS:
        path = directory / name
        if path.is_file():
            text_by_doc[name] = path.read_text(encoding="utf-8-sig")
            if not text_by_doc[name].strip():
                issues.append("Empty document: " + name)
    cards = sorted(
        path for path in directory.iterdir()
        if path.is_file() and path.suffix.lower() == ".png"
    )
    if not cards:
        issues.append("No PNG cards.")
    if expected_count is not None and len(cards) != expected_count:
        issues.append(f"Expected {expected_count} cards; found {len(cards)}.")
    numbered = []
    for path in cards:
        match = re.fullmatch(r"(\d{2,})_.+\.png", path.name, flags=re.IGNORECASE)
        if not match:
            issues.append("Invalid image filename: " + path.name)
        else:
            numbered.append((int(match.group(1)), path))
    numbered.sort(key=lambda item: item[0])
    numbers = [number for number, _ in numbered]
    if numbers and numbers != list(range(numbers[0], numbers[0] + len(numbers))):
        issues.append("Image numbering has gaps or duplicates.")
    for number, path in numbered:
        expected_name = f"{number:02d}_"
        if not path.name.startswith(expected_name):
            issues.append("Inconsistent zero padding: " + path.name)
    dimensions = {}
    for path in cards:
        try:
            width, height = png_size(path)
            dimensions[path.name] = [width, height]
            if width * 4 != height * 3:
                issues.append("Not 3:4: " + path.name)
            if size is not None and (width, height) != size:
                issues.append("Unexpected size: " + path.name)
        except (OSError, ValueError) as error:
            issues.append(f"Unreadable image {path.name}: {error}")
    ordered_cards = [path for _, path in numbered]
    for doc in ("00_图片顺序.md", "00_章节文案.md"):
        if doc not in text_by_doc:
            continue
        lines = text_by_doc[doc].splitlines()
        positions = []
        for card in ordered_cards:
            hits = [index for index, line in enumerate(lines) if card.name in line]
            if len(hits) != 1:
                issues.append(f"{doc}: {card.name} appears on {len(hits)} lines; expected one.")
            else:
                positions.append(hits[0])
        if positions != sorted(positions):
            issues.append(doc + ": card order differs from image numbering.")
        mentioned = set(re.findall(r"\d{2,}_[^\s<>\[\]()/\\\x60]+\.png", text_by_doc[doc]))
        extra = mentioned - {path.name for path in cards}
        if extra:
            issues.append(doc + ": references missing images: " + str(sorted(extra)))
    return {
        "ok": not issues,
        "directory": str(directory.resolve()),
        "image_count": len(cards),
        "markdown_files": sorted(actual_docs),
        "dimensions": dimensions,
        "issues": issues,
        "scope": "File structure and document coverage only; visual and text fidelity require inspection.",
    }


def parse_size(value):
    if not re.fullmatch(r"[1-9]\d*x[1-9]\d*", value):
        raise argparse.ArgumentTypeError("Use WIDTHxHEIGHT, for example 1086x1448.")
    return tuple(map(int, value.split("x")))


def positive_int(value):
    result = int(value)
    if result < 1:
        raise argparse.ArgumentTypeError("Expected a positive integer.")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--expected-count", type=positive_int)
    parser.add_argument("--size", type=parse_size)
    args = parser.parse_args()
    result = validate(args.directory, args.expected_count, args.size)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
