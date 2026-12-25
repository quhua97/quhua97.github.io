#!/usr/bin/env python3
"""Sync the public subset of the Obsidian vault into Quartz content/.

Source:  D:/QH/我的真菌世界
Target:  D:/QH/MyFungalWorld-Site/content

Folder mapping keeps site URLs clean while the Obsidian vault keeps numeric prefixes:
  00-Home/主页.md  ->  index.md
  01-Classification/  ->  classification/
  02-Updates/         ->  updates/
  03-Literature/      ->  literature/

Only notes with `publish: true` in frontmatter are copied.
Private/template/attachment/.obsidian folders are never copied.
"""

from pathlib import Path
import re
import shutil

VAULT = Path(r"D:\QH\我的真菌世界")
CONTENT = Path(__file__).resolve().parent.parent / "content"

FOLDER_MAP = {
    "01-Classification": "classification",
    "02-Updates": "updates",
    "03-Literature": "literature",
}

LINK_MAP = {
    "01-Classification/": "classification/",
    "02-Updates/": "updates/",
    "03-Literature/": "literature/",
}


def has_publish_true(text: str) -> bool:
    if not text.startswith("---"):
        return False
    end = text.find("\n---", 3)
    if end == -1:
        return False
    frontmatter = text[3:end]
    return bool(re.search(r"^publish:\s*(true|[\"']true[\"'])\s*$", frontmatter, re.M))


def rewrite_links(text: str) -> str:
    for old, new in LINK_MAP.items():
        text = text.replace(f"[[{old}", f"[[{new}")
    return text


def main() -> None:
    if not VAULT.is_dir():
        raise SystemExit(f"Vault not found: {VAULT}")

    for item in CONTENT.glob("*"):
        if item.name == ".gitkeep":
            continue
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()

    copied, skipped = [], []

    home = VAULT / "00-Home" / "主页.md"
    if home.is_file():
        text = home.read_text(encoding="utf-8")
        if has_publish_true(text):
            (CONTENT / "index.md").write_text(rewrite_links(text), encoding="utf-8", newline="\n")
            copied.append("index.md")
        else:
            skipped.append("00-Home/主页.md (publish != true)")

    # Canvas files kept in 00-Home are embedded by both index.md and
    # classification/树状视图.md; Quartz resolves embeds relative to each page,
    # so publish a copy at the site root and in classification/.
    for canvas in sorted((VAULT / "00-Home").glob("*.canvas")):
        text = rewrite_links(canvas.read_text(encoding="utf-8"))
        for old, new in LINK_MAP.items():
            text = text.replace(f'"{old}', f'"{new}')
        for dst in (CONTENT / canvas.name, CONTENT / "classification" / canvas.name):
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(text, encoding="utf-8", newline="\n")
        copied.append(canvas.name)
        copied.append(f"classification/{canvas.name}")

    for src_folder, dst_folder in FOLDER_MAP.items():
        src_dir = VAULT / src_folder
        if not src_dir.is_dir():
            continue
        for md in sorted(src_dir.rglob("*.md")):
            rel = md.relative_to(src_dir).as_posix()
            text = md.read_text(encoding="utf-8")
            if not has_publish_true(text):
                skipped.append(f"{src_folder}/{rel} (publish != true)")
                continue
            dst = CONTENT / dst_folder / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(rewrite_links(text), encoding="utf-8", newline="\n")
            copied.append(f"{dst_folder}/{rel}")

        # Canvas files have no frontmatter; Quartz publishes them when referenced
        # by a published note (explicit-publish plugin).
        for canvas in sorted(src_dir.rglob("*.canvas")):
            rel = canvas.relative_to(src_dir).as_posix()
            text = canvas.read_text(encoding="utf-8")
            text = rewrite_links(text)
            for old, new in LINK_MAP.items():
                text = text.replace(f'"{old}', f'"{new}')
            dst = CONTENT / dst_folder / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(text, encoding="utf-8", newline="\n")
            copied.append(f"{dst_folder}/{rel}")

    print(f"Copied {len(copied)} note(s):")
    for c in copied:
        print("  +", c)
    if skipped:
        print(f"Skipped {len(skipped)} note(s):")
        for s in skipped:
            print("  -", s)


if __name__ == "__main__":
    main()
