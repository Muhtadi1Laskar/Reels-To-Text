import yt_dlp
from pathlib import Path
import os
import json

from utils import (
    generate_file_path,
    parse_file_name,
    flatten_video_directory,
    get_base_url,
    write_json,
    clean_and_select_title
)

VIDEO_FOLDER_PATH = Path(__file__).resolve().parent

VIDEO_TITLE_KEY = {
    "https://www.instagram.com": {
        "description_key": "description",
        "embedding_base_url": "https://www.instagram.com/reel"
    },
    "https://youtube.com": {
        "description_key": "title",
        "embedding_base_url": "https://www.youtube.com/embed"
    },
    "https://www.facebook.com": {
        "description_key": "title",
        "embedding_base_url": "https://www.facebook.com/reel"
    }
}


def download_reel(url, output_folder, file_name="sample"):
    ydl_opts = {
        "outtmpl": str(output_folder / file_name),
        "format": "bestvideo+bestaudio/best",
        "merge_output_format": "mp4",
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

        website_url = get_base_url(url)
        account_url = f"{get_base_url(url)}/{info.get("channel")}"
        video_id = info.get("id")
        

        video_title_key = VIDEO_TITLE_KEY.get(website_url, {}).get("description_key") or None
        embedding_url_key = VIDEO_TITLE_KEY.get(website_url, {}).get("embedding_base_url") or None

        embedded_url = f"{embedding_url_key}/{video_id}/"

        video_title = clean_and_select_title(info.get(video_title_key))

        print("Thumbnail: ", info.get("thumbnail"))

        creator_data = {
            "account_name": info.get("channel") or info.get("uploader"),
            "video_title": video_title,
            "video_id": video_id,
            "video_url": info.get("webpage_url") or url,
            "account_url": info.get("channel_url") or account_url,
            "thumbnail_url": info.get("thumbnail"),
            "website_url": website_url,
            "account_id": info.get("channel_id"),
            "embedded_url": embedded_url
        }

        ydl.download([url])

        return creator_data


def main():
    file_name, url = parse_file_name()
    existing_file_path = VIDEO_FOLDER_PATH / "video" / f"{file_name}.mp4"

    if Path(existing_file_path).exists():
        print(f"{file_name}.mp4 already exists. Moving on to the next step\n")

        return None

    # Name of the folder where the downloaded videos will be saved
    output_folder_path = Path("video")  

    # Name of the folder where all the data
    # (video meta-data, transcript and the LLM results)
    # will be saved under a sub-folder with the sanme name as the video)
    video_result_path = Path(file_name)  

    # The full path of the video folder
    download_folder_path = generate_file_path("video", output_folder_path) 
    
    # The full path of the sub-folder inside
    # the "output-results" to store everything related to the video
    result_folder_path = generate_file_path(
        "output-results", video_result_path
    )

    os.makedirs(result_folder_path, exist_ok=True)

    print("\n\n" + str(download_folder_path) + "\n\n")

    meta_data = download_reel(url, download_folder_path, file_name)

    if meta_data:
        output_path = result_folder_path / f"metadata.json"
        
        write_json(output_path, meta_data)

    print("\n ---- Organizing the files ---- ")
    flatten_video_directory()

main()
