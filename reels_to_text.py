from utils import parse_url, hash_data
import subprocess
import sys
import uuid

def main():
    url = parse_url(description="Pipeline to transcribe reels and extract entities.")

    full_hash = hash_data(url)
    short_hash = full_hash[:12]

    target_name = f"reel_{short_hash}"

    try:
        # print(f"--- Step 0/4: Starting OLLAMA ---")
        # result_ollama = subprocess.run(['ollama', 'run', 'qwen2.5:1.5b', '"Reply with only okay"'])
        
        # print(f"--- Step 1/5: Downloading the video '{url}' ---")
        # result_video = subprocess.run(
        #     [sys.executable, "-u", "download_reels.py", target_name, url],
        #     check=True
        # )

        # print(f"--- Step 2/5: Starting transcription for '{target_name}' ---")
        # result_transcribe = subprocess.run(
        #     [sys.executable, "-u", "transcribe.py", target_name, url],
        #     check=True
        # )

        print(f"\n--- Step 3/5: Extracting entities for '{target_name}' ---")
        # result_extract = subprocess.run(
        #     [sys.executable, "-u", "ollma_extract_entities.py", target_name, url],
        #     check=True
        # )
        result_extract = subprocess.run(
            [sys.executable, "-u", "local_model_extraction.py", target_name, url],
            check=True
        )

        print(f"\n--- Step 4/5: Extracting external meta data for '{target_name}' ---")
        result_extract = subprocess.run(
            [sys.executable, "-u", "test.py", target_name, url],
            check=True
        )

        print(f"\n--- Step 6/5: Saving to Database for '{target_name}' ---")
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