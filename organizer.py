"""
Smart File Organizer & Duplicate Cleaner
------------------------------------------
A command-line tool that:
  1. Sorts files in a target folder into sub-folders by file type
     (Images, Documents, Videos, Audio, Archives, Code, Others).
  2. Finds duplicate files using an MD5 content hash (not just filename)
     and moves the duplicates into a separate "Duplicates" folder so
     nothing is deleted by accident.
  3. Logs every action taken to organizer_log.txt so runs are auditable.

Usage:
    python organizer.py <folder_path> [--dry-run]

    --dry-run   Show what WOULD happen without moving/changing any files.
"""

import argparse
import hashlib
import os
import shutil
import sys
from datetime import datetime

FILE_CATEGORIES = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".xlsx", ".pptx", ".csv"},
    "Videos": {".mp4", ".mov", ".avi", ".mkv", ".webm"},
    "Audio": {".mp3", ".wav", ".flac", ".aac"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Code": {".py", ".js", ".html", ".css", ".java", ".cpp", ".c", ".json"},
}
OTHER_CATEGORY = "Others"
DUPLICATES_FOLDER = "Duplicates"
LOG_FILE = "organizer_log.txt"


def get_category(filename):
    ext = os.path.splitext(filename)[1].lower()
    for category, extensions in FILE_CATEGORIES.items():
        if ext in extensions:
            return category
    return OTHER_CATEGORY


def file_hash(path, block_size=65536):
    """Return the MD5 hash of a file's contents."""
    hasher = hashlib.md5()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(block_size), b""):
            hasher.update(block)
    return hasher.hexdigest()


def unique_destination(dest_folder, filename):
    """Avoid overwriting a file that already exists at the destination."""
    base, ext = os.path.splitext(filename)
    candidate = filename
    counter = 1
    while os.path.exists(os.path.join(dest_folder, candidate)):
        candidate = f"{base}_{counter}{ext}"
        counter += 1
    return candidate


def organize(folder_path, dry_run=False):
    if not os.path.isdir(folder_path):
        print(f"Error: '{folder_path}' is not a valid directory.")
        sys.exit(1)

    log_lines = [f"=== Run started {datetime.now().isoformat(timespec='seconds')} ==="]
    seen_hashes = {}  # hash -> original file path
    moved_count = 0
    duplicate_count = 0

    # Only look at files directly inside the folder (skip sub-folders we create)
    skip_dirs = set(FILE_CATEGORIES.keys()) | {OTHER_CATEGORY, DUPLICATES_FOLDER}
    entries = [
        f for f in os.listdir(folder_path)
        if os.path.isfile(os.path.join(folder_path, f)) and f != LOG_FILE
    ]

    for filename in entries:
        full_path = os.path.join(folder_path, filename)
        h = file_hash(full_path)

        if h in seen_hashes:
            # Duplicate found
            dest_dir = os.path.join(folder_path, DUPLICATES_FOLDER)
            duplicate_count += 1
            line = f"DUPLICATE: '{filename}' matches '{seen_hashes[h]}' -> would move to {DUPLICATES_FOLDER}/"
        else:
            seen_hashes[h] = filename
            category = get_category(filename)
            dest_dir = os.path.join(folder_path, category)
            moved_count += 1
            line = f"MOVE: '{filename}' -> {category}/"

        if dry_run:
            log_lines.append("[DRY RUN] " + line)
            print("[DRY RUN] " + line)
            continue

        os.makedirs(dest_dir, exist_ok=True)
        safe_name = unique_destination(dest_dir, filename)
        shutil.move(full_path, os.path.join(dest_dir, safe_name))
        log_lines.append(line)
        print(line)

    summary = f"Done. {moved_count} file(s) organized, {duplicate_count} duplicate(s) found."
    log_lines.append(summary)
    print(summary)

    if not dry_run:
        with open(os.path.join(folder_path, LOG_FILE), "a") as log:
            log.write("\n".join(log_lines) + "\n\n")


def main():
    parser = argparse.ArgumentParser(description="Smart File Organizer & Duplicate Cleaner")
    parser.add_argument("folder", help="Path to the folder you want to organize")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without moving files")
    args = parser.parse_args()
    organize(args.folder, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
