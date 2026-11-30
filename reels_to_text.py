from utils import parse_url, hash_data
import subprocess
import sys
import uuid

def main():
    # target_name, url = parse_file_name(description="Pipeline to transcribe reels and extract entities.")
    url = parse_url(description="Pipeline to transcribe reels and extract entities.")

    full_hash = hash_data(url)
    short_hash = full_hash[:12]

    
    target_name = f"reel_{short_hash}"

    try:
        print(f"--- Step 1/4: Downloading the video '{url}' ---")
        result_video = subprocess.run(
            [sys.executable, "-u", "download_reels.py", target_name, url],
            check=True
        )

        print(f"--- Step 2/4: Starting transcription for '{target_name}' ---")
        result_transcribe = subprocess.run(
            [sys.executable, "-u", "transcribe.py", target_name, url],
            check=True
        )

        print(f"\n--- Step 3/4: Extracting entities for '{target_name}' ---")
        result_extract = subprocess.run(
            [sys.executable, "-u", "ollma_extract_entities.py", target_name, url],
            check=True
        )

        print(f"\n--- Step 4/4: Saving to Database for '{target_name}' ---")
        result_extract = subprocess.run(
            [sys.executable, "-u", "store-to-db.py", target_name, url],
            check=True
        )

        print(f"\nPipeline completed successfully for '{target_name}'!")

    except subprocess.CalledProcessError as e:
        print(f"\nPipeline failed during execution. Exit code: {e.returncode}", file=sys.stderr)
        sys.exit(e.returncode)


if __name__ == "__main__":
    main()