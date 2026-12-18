import asyncio
import httpx
import os

from dotenv import load_dotenv
from utils import normalize_title
import json

load_dotenv()

TMDB_URL_SEARCH = "https://api.themoviedb.org/3/search/movie"
TMDB_URL_DETAILS = "https://api.themoviedb.org/3/movie"
TMDB_IMAGE_URL = "https://image.tmdb.org/t/p/w600_and_h900_face"

BEARER_TOKEN = os.getenv("TMDB_API_KEY")

HEADERS = {"Authorization": f"Bearer {BEARER_TOKEN}"}


async def fetch_movie_info(client, data, semaphore):
    title = (data.get("title") or "").strip() 
    director = (data.get("creator") or "").strip() or None

    async with semaphore:
        try:
            # First request: search for the movie.
            response = await client.get(
                TMDB_URL_SEARCH, headers=HEADERS, params={"query": title}
            )
            response.raise_for_status()

            data = response.json()

        except httpx.HTTPStatusError as error:
            print(f"API error for: '{title}': " f"{error.response.status_code}")

            return {
                "title": title,
                "lookup": {
                    "status": "lookup_failed",
                    "provider": "tmdb",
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
                    "provider": "tmdb",
                    "thumbnail": None,
                    "candidates": [],
                },
            }

        normalized_title = normalize_title(title)

        matched_movie = next(
            (
                item
                for item in data.get("results", [])
                if (
                    normalize_title(item.get("title", "")) == normalized_title
                    or normalize_title(item.get("original_title", ""))
                    == normalized_title
                )
            ),
            None,
        )

        if matched_movie:
            movie_id = matched_movie.get("id")

            try:
                # Second request: fetch movie details and credits.
                details_url = f"{TMDB_URL_DETAILS}/{movie_id}"

                response = await client.get(
                    details_url,
                    headers=HEADERS,
                    params={"append_to_response": "credits"},
                )
                response.raise_for_status()

                data = response.json()

            except httpx.HTTPStatusError as error:
                print(f"API error for: '{title}': " f"{error.response.status_code}")

                return {
                    "title": title,
                    "lookup": {
                        "status": "lookup_failed",
                        "provider": "tmdb",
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
                        "provider": "tmdb",
                        "thumbnail": None,
                        "candidates": [],
                    },
                }

            poster_path = data.get("poster_path")

            thumbnail = f"{TMDB_IMAGE_URL}/{poster_path}" if poster_path else None

            directors = [
                person.get("name")
                for person in data.get("credits", {}).get("crew", [])
                if person.get("job") == "Director"
            ]

            genres = [genre.get("name") for genre in data.get("genres", [])]

            candidates = {
                "title": data.get("title"),
                "authors": directors,
                "publishedDate": data.get("release_date"),
                "categories": genres,
                "thumbnail": thumbnail,
                "info_url": (
                    data.get("homepage")
                    or f"https://www.themoviedb.org/movie/{movie_id}"
                ),
                "description": data.get("overview"),
                "page_count": data.get("runtime")
            }

        else:
            candidates = {}

    if not candidates:
        return {
            "title": title,
            "lookup": {
                "status": "not_found",
                "provider": "tmdb",
                "thumbnail": None,
                "candidates": {},
            },
        }

    return {
        "title": title,
        "lookup": {
            "status": "review_required",
            "provider": "tmdb",
            "thumbnail": None,
            "candidates": candidates,
        },
    }


async def main(titles, content_type):
    content_fetch_functions = {"movies": fetch_movie_info}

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
    titles = ["Once Upon a Time in Hollywood"]

    result = asyncio.run(main(titles, "movies"))
    print(json.dumps(result, indent=4))
