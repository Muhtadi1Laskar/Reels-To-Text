from pathlib import Path
from urllib.parse import urlparse
import shutil
import argparse
import json
import hashlib
import re
import html
from bs4 import BeautifulSoup


def parse_file_name(description=""):
    parser = argparse.ArgumentParser(description=description)

    parser.add_argument("url", help="URL of the instagram reel")
    parser.add_argument("file_name", help="Name of the input text file")

    args = parser.parse_args()

    # return [args.file_name, args.url]
    return [args.url, args.file_name]

def parse_url(description=""):
    parser = argparse.ArgumentParser(description=description)

    parser.add_argument("url", help="URL of the instagram reel")

    args = parser.parse_args()

    return args.url


def generate_file_path(folder, file_name):
    script_dir = Path(__file__).resolve().parent
    output_folder = Path(script_dir / folder)

    output_folder.mkdir(parents=True, exist_ok=True)

    output_path = output_folder / file_name

    return output_path


def flatten_video_directory():
    # Get the parent 'video' folder relative to this script
    script_dir = Path(__file__).resolve().parent
    parent_path = script_dir / "video"

    print(f"Target Parent Directory: {parent_path}")

    if not parent_path.exists():
        print("Error: The 'video' folder does not exist.")
        return

    # Find all .mp4 files that are nested inside subfolders (not sitting directly in 'video')
    nested_mp4s = [f for f in parent_path.rglob("*.mp4") if f.parent != parent_path]

    if not nested_mp4s:
        print("No nested .mp4 files found to move.")
        return

    for mp4_file in nested_mp4s:
        target_path = parent_path / mp4_file.name

        # Handle file name collisions if multiple folders have 'mp4.mp4'
        if target_path.exists():
            base = mp4_file.stem
            suffix = mp4_file.suffix
            counter = 1
            while target_path.exists():
                target_path = parent_path / f"{base}_{counter}{suffix}"
                counter += 1

        # Move the file to the main parent folder
        shutil.move(str(mp4_file), str(target_path))
        print(f"Moved: {mp4_file.name} -> Main video folder")

    # Clean up and delete any empty subfolders left behind (deepest first)
    sub_dirs = sorted(
        [d for d in parent_path.rglob("*") if d.is_dir()],
        key=lambda p: len(p.parts),
        reverse=True,
    )

    for dir_path in sub_dirs:
        try:
            if not any(dir_path.iterdir()):
                dir_path.rmdir()
                print(f"Deleted empty folder: {dir_path.name}")
        except Exception as e:
            print(f"Could not delete folder {dir_path.name}: {e}")

    print("\nDone! All files are now flattened into the main video folder.")

    print("\nFlattening complete!\n")


def get_base_url(url):
    parsed = urlparse(url)

    return f"{parsed.scheme}://{parsed.netloc}"


def write_json(file_path, data):
    # if not Path(file_path).is_file():
    #     raise FileNotFoundError(f"Required file not found: {file_path}")

    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)

def read_json(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

        return data


def hash_data(data):
    text = data.encode("utf-8")
    return hashlib.sha256(text).hexdigest()


def clean_and_select_title(text):
    text = text.strip()

    if not text:
        return ""

    match = re.match(r"^.*?[.!?](?=\s|$)", text, re.DOTALL)
    first_sentence = match.group(0) if match else text

    cleaned_sentence = re.sub(r"\s*#\w+", "", first_sentence)

    return re.sub(r"\s+", " ", cleaned_sentence).strip()

def normalize_title(text: str) -> str:
    if not text:
        return text
    """
    Removes everything except English alphabets (a-z, A-Z) and spaces,
    collapses multiple spaces, and converts the entire string to lowercase.
    
    :param text: The input string.
    :return: The cleaned, lowercase string.
    """
    # 1. Remove anything that isn't a letter (a-z, A-Z) or whitespace
    cleaned = re.sub(r'[^a-zA-Z\s]', '', text)
    
    # 2. Collapse multiple spaces, trim leading/trailing whitespace, and convert to lowercase
    return re.sub(r'\s+', ' ', cleaned).strip().lower()



def clean_rich_text(raw_text: str) -> str:
    """
    Cleans HTML-wrapped text containing literal Unicode escape sequences
    (e.g., \\u2014, \\u2019) and HTML entities while preserving punctuation
    and paragraph separation.

    :param raw_text: The messy input string.
    :return: Clean, human-readable text.
    """
    if not raw_text:
        return ""

    # 1. Remove stray trailing quotes if the string came from a raw JSON/CSV dump
    text = raw_text.strip().strip('"')

    # 2. Decode literal Unicode escape sequences (e.g., '\u2014' -> '—', '\u2019' -> '’')
    # We use a regex callback so valid UTF-8 characters (like Bangla or emojis) aren't corrupted
    text = re.sub(
        r'\\u([0-9a-fA-F]{4})',
        lambda match: chr(int(match.group(1), 16)),
        text
    )

    # 3. Unescape any HTML entities (e.g., '&amp;' -> '&', '&quot;' -> '"')
    text = html.unescape(text)

    # 4. Use BeautifulSoup to cleanly strip HTML tags (<p>, <em>, etc.)
    # separator=" " ensures closing tags like </p><p> don't mash words together
    soup = BeautifulSoup(text, "html.parser")
    clean_text = soup.get_text(separator=" ")

    # 5. Normalize whitespace (collapse multiple spaces into one and trim edges)
    clean_text = re.sub(r'\s+', ' ', clean_text).strip()

    return clean_text