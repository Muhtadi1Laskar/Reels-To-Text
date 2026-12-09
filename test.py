import requests
import asyncio
import httpx
import itertools
import os
from dotenv import load_dotenv
from utils import parse_file_name, generate_file_path, read_json, write_json

load_dotenv()

GOOGLE_BOOKS_API_KEY = os.getenv("GOOGLE_BOOKS_API")

GOOGLE_BOOKS_URL = (
    "https://www.googleapis.com/books/v1/volumes"
)


async def fetch_book_info(client, title, semaphore):
    title = title.get("title")

    params = {
        "q": f'intitle:"{title}"',
        "key":GOOGLE_BOOKS_API_KEY,
        "maxResults": 1,
    }

    async with semaphore:
        try:
            response = await client.get(
                    GOOGLE_BOOKS_URL, 
                    params=params
                )
            response.raise_for_status()
            
            data = response.json()

        except httpx.HTTPStatusError as error:
             print(f"API error for: '{title}': {error.response.status_code}")

             return {
                "title": title,
                "lookup": {
                    "status": "lookup_failed",
                    "provider": "google_books",
                    "thumbnail": None,
                    "candidates": []
                }
            }

        except (httpx.RequestError, ValueError) as error:
            print(f"Request failed for '{title}': {error}")

            return {
                "title": title,
                "lookup": {
                    "status": "lookup_failed",
                    "provider": "google_books",
                    "thumbnail": None,
                    "candidates": []
                }
            }
             
    candidates = []

    for item in data.get("items", []):
        info = item.get("volumeInfo", {})
        # candidates.append(
        #     {
        #         "title": info.get("title"),
        #         "authors": info.get("authors", ["Unknown"]),
        #         "publishedDate": info.get("publishedDate"),
        #         "categories": info.get("categories"),
        #         # "isbn": info.get("industryIdentifiers"),
        #         "thumbnail": info.get("imageLinks", {}).get("thumbnail"),
        #         "info_url": info.get("infoLink"),
        #         "description": info.get("description")
        #     }
        # )
        candidates = {
            "title": info.get("title"),
            "authors": info.get("authors", ["Unknown"]),
            "publishedDate": info.get("publishedDate"),
            "categories": info.get("categories"),
            # "isbn": info.get("industryIdentifiers"),
            "thumbnail": info.get("imageLinks", {}).get("thumbnail"),
            "info_url": info.get("infoLink"),
            "description": info.get("description")
        }

    if not candidates:

        return {
            "title": title,
            "lookup": {
                "status": "not_found",
                "provider": "google_books",
                "thumbnail": None,
                "candidates": {}
            }
        }

    # Keep candidates instead of automatically
    # accepting the first result.
    return {
        "title": title,
        "lookup": {
            "status": "review_required",
            "provider": "google_books",
            "thumbnail": None,
            "candidates": candidates
        }
    }

async def main(titles, content_type):
    content_fetch_funtions = {
         "book": fetch_book_info
    }
    function_type = content_fetch_funtions.get(content_type)

    if function_type is None:
        print("Please provide a content type (books, movies, comics, manga or anime)")
        return []
    
    semaphore = asyncio.Semaphore(5)
    timeout = httpx.Timeout(20.0)

    async with httpx.AsyncClient(timeout=timeout) as client:
        tasks = [
            function_type(client, title, semaphore)
            for title in titles
        ]

        results = await asyncio.gather(*tasks)

    return results


if __name__ == "__main__":
    file_name, _ = parse_file_name()
    # file_name = "reel_3f43a4d66f9c"

    meta_data_file_path = generate_file_path(
        "output-results", f"{file_name}/metadata.json"
    )
    recommendations_file_path = generate_file_path(
        "output-results", f"{file_name}/result.json"
    )
    recommendations = read_json(recommendations_file_path)
    content_type = recommendations.get("video_type") or None

    titles = recommendations.get("items")

    result = asyncio.run(main(titles, content_type))

    # for item in result:
    #         print("Title: ", item.get("title"))
    #         print("Authors: ", ' '.join(item.get("authors")))
    #         print("Published Date: ", item.get("publishedDate"))
    #         print("Thumbnail: ", item.get("thumbnail"))
    #         print("Category: ", item.get("categories"))
    #         # print("ISBN: ", item.get("isbn"))
    #         print(item.get("title"), item.get("lookup"))
    #         print("\n")

    if result is not None:
         result_json_path = f"{file_name}/external_meta_data.json"
         result_folder_path = generate_file_path("output-results", result_json_path)

         data = {
              "video_type": content_type,
              "items": result
         }

         write_json(result_folder_path, data)
