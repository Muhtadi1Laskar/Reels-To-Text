import requests
import asyncio
import httpx
import itertools
import os
from dotenv import load_dotenv
from urllib.parse import urlparse

from utils import (
    parse_file_name, 
    generate_file_path, 
    read_json, 
    write_json
)
from Metadata_extraction.get_movies import fetch_movie_info
from Metadata_extraction.get_comics import fetch_comics_info
from Metadata_extraction.get_anime import fetch_anime_info
from Metadata_extraction.get_manga import fetch_manga_info


load_dotenv()

GOOGLE_BOOKS_API_KEY = os.getenv("GOOGLE_BOOKS_API")

GOOGLE_BOOKS_URL = (
    "https://www.googleapis.com/books/v1/volumes"
)

HARDCOVER_BOOK_TOKEN = os.getenv("HARDCOVER_BOOK_TOKEN")


def fetch_thumbnail_images(name):
    QUERY = """
        query ExactBookTitle($title: String!) {
            books(
                where: { title: { _eq: $title } }
                order_by: { users_count: desc }
                limit: 1
            ) {
                image { url }
            }
        }
    """

    variables = { "title": name }

    try:
        response = requests.post(
            "https://api.hardcover.app/v1/graphql",
            json={
                "query": QUERY,
                "variables": variables,
            },
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Authorization": f"Bearer {HARDCOVER_BOOK_TOKEN}"
            },
            timeout=10
        )
        response.raise_for_status()

        data = response.json()

        if "errors" in data: 
            print(f"GraphQL error for '{name}': {data['errors']}")
            return []
        
        return (data.get("data") or {}).get("books") or []
    
    except requests.exceptions.HTTPError as http_err:
        print(f"HTTP error occurred: {http_err} - Status Code: {response.status_code}")
        return []
    except requests.exceptions.Timeout:
        print("Request timed out after 10 seconds.")
        return []
    except requests.exceptions.RequestException as err:
        print(f"Network or connection error: {err}")
        return []

async def fetch_book_info(client, data, semaphore):
    title = (data.get("title") or "").strip() 
    author = (data.get("creator") or "").strip() or None

    thumbnail_list = fetch_thumbnail_images(title)

    if thumbnail_list is None:
        thumbnail_list = []

    query = f"intitle:'{title}'"
    if author:
        query = f"{query}:inauthor:'{author}'"

    print("Selected Query: ", query)

    params = {
        "q": query,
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
    thumbnail = ""

    for item in data.get("items", []):
        info = item.get("volumeInfo", {})

        if len(thumbnail_list) == 0 or thumbnail_list is None:
            thumbnail = info.get("imageLinks", {}).get("thumbnail")
        
        
        if len(thumbnail_list) > 0:
            thumbnail_part = thumbnail_list[0].get("image") or None
            
            if thumbnail_part:
                thumbnail = thumbnail_part.get("url")
            else:
                thumbnail = info.get("imageLinks", {}).get("thumbnail")
        
        candidates = {
            "title": info.get("title"),
            "authors": info.get("authors", ["Unknown"]),
            "publishedDate": info.get("publishedDate"),
            "categories": info.get("categories"),
            # "isbn": info.get("industryIdentifiers"),
            "thumbnail": thumbnail,
            "info_url": info.get("infoLink"),
            "description": info.get("description"),
            "page_count": info.get("page_count", None)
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
         "book": fetch_book_info,
         "movie": fetch_movie_info,
         "comic": fetch_comics_info,
         "anime": fetch_anime_info,
         "manga": fetch_manga_info,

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

    if result is not None:
         result_json_path = f"{file_name}/external_meta_data.json"
         result_folder_path = generate_file_path("output-results", result_json_path)

         data = {
              "video_type": content_type,
              "items": result
         }

         write_json(result_folder_path, data)
