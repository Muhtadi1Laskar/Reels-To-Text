import asyncio
import httpx
import os

from dotenv import load_dotenv
from utils import normalize_title, clean_rich_text
import json


load_dotenv()

COMIC_VINE_SEARCH = "https://comicvine.gamespot.com/api/search/"
TMDB_URL_DETAILS = "https://api.themoviedb.org/3/movie"
TMDB_IMAGE_URL = "https://image.tmdb.org/t/p/w600_and_h900_face"

API_KEY = os.getenv("COMIC_VINE_API_KEY")

async def fetch_comics_info(client, title, semaphore):
    title = title.get("title")

    print(title, API_KEY)

    params = {
        "api_key": API_KEY,
        "query": title,
        "format": "json"
    }

    headers = {
      "User-Agent": "MyComicApp/1.0 (contact@example.com)"
    }

    async with semaphore:
        try:
            # First request: search for the comic.
            response = await client.get(
                COMIC_VINE_SEARCH, params=params, headers=headers
            )
            response.raise_for_status()

            data = response.json()

        except httpx.HTTPStatusError as error:
            print(f"API error for: '{title}': " f"{error.response.status_code}")

            return {
                "title": title,
                "lookup": {
                    "status": "lookup_failed",
                    "provider": "comic vine",
                    "thumbnail": None,
                    "candidates": [],
                },
            }

        except (httpx.RequestError, ValueError) as error:
            print(f"Request failed for '{title}': {error}")

            return {
                "title": title,
                "lookup": {
                    "status": "lookup_failed",
                    "provider": "comic vine",
                    "thumbnail": None,
                    "candidates": [],
                },
            }

        normalized_title = normalize_title(title)

        matched_comics = next(
            (
                item
                for item in data.get("results", [])
                if normalize_title(item.get("name", "")) == normalized_title
            ),
            None,
        )

        if matched_comics:
            issue_details_url = (
                matched_comics.get("first_issue", {}).get("api_detail_url") or 
                matched_comics.get("api_detail_url")
            )


            try:
                # Second request: fetch comics details and credits.
                details_url = issue_details_url
                print("Details URL: ", details_url, title)

                response = await client.get(
                    details_url,
                    params=params,
                    headers=headers
                )
                response.raise_for_status()

                data = response.json()

            except httpx.HTTPStatusError as error:
                print(f"API error for: '{title}': " f"{error.response.status_code}")

                return {
                    "title": title,
                    "lookup": {
                        "status": "lookup_failed",
                        "provider": "comic vine",
                        "thumbnail": None,
                        "candidates": [],
                    },
                }

            except (httpx.RequestError, ValueError) as error:
                print(f"Request failed for '{title}': {error}")

                return {
                    "title": title,
                    "lookup": {
                        "status": "lookup_failed",
                        "provider": "comic vine",
                        "thumbnail": None,
                        "candidates": [],
                    },
                }

            data = data.get("results") if data else {}

            poster_path = data.get("image")

            thumbnail = poster_path.get("original_url") if poster_path else None

            writers = [
                person.get("name")
                for person in data.get("person_credits", {}) if person.get("role") == "writer"
            ]

            description = data.get("description", None)
            clean_description = clean_rich_text(description) if description else None

            candidates = {
                "title": data.get("volumne", {}).get("name", title),
                "authors": writers,
                "publishedDate": data.get("store_date"),
                "categories": None,
                "thumbnail": thumbnail,
                "info_url": data.get("site_detail_url"),
                "description": clean_description,
                "page_count": None
            }

        else:
            candidates = {}

    if not candidates:
        return {
            "title": title,
            "lookup": {
                "status": "not_found",
                "provider": "comic vine",
                "thumbnail": None,
                "candidates": {},
            },
        }

    return {
        "title": title,
        "lookup": {
            "status": "review_required",
            "provider": "comic vine",
            "thumbnail": None,
            "candidates": candidates,
        },
    }


async def main(titles, content_type):
    content_fetch_functions = {"comics": fetch_comics_info}

    function_type = content_fetch_functions.get(content_type)

    if function_type is None:
        print(
            "Please provide a content type " "(books, movies, comics, manga or anime)"
        )
        return []

    semaphore = asyncio.Semaphore(5)
    timeout = httpx.Timeout(20.0)

    async with httpx.AsyncClient(timeout=timeout) as client:
        tasks = [function_type(client, title, semaphore) for title in titles]

        results = await asyncio.gather(*tasks)

    return results


if __name__ == "__main__":
    titles = [
        {
            "title": "Fireborn",
            "creator": None,
            "recommendation": False
        },
        # {
        #     "title": "Cure",
        #     "creator": None,
        #     "recommendation": False
        # },
        # {
        #     "title": "Before Sunrise",
        #     "creator": None,
        #     "recommendation": False
        # },
        # {
        #     "title": "Insundee",
        #     "creator": None,
        #     "recommendation": False
        # },
        # {
        #     "title": "Silence",
        #     "creator": None,
        #     "recommendation": False
        # }
    ]

    result = asyncio.run(main(titles, "comics"))
    print(json.dumps(result, indent=4))
