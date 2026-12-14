import asyncio
import httpx
import os

from dotenv import load_dotenv
from utils import normalize_title, clean_rich_text
import json

load_dotenv()

ANILIST_URL = "https://graphql.anilist.co"


async def fetch_anime_info(client, title, semaphore):
    title = title.get("title")
    media_type = title.get("")

    QUERY = """
        query ($search: String) {
            Media(search: $search, type: ANIME) {
                id
                idMal
                title {
                    english
                }
                description(asHtml: false)
                coverImage {
                    large
                }
                genres
                averageScore
                startDate {
                    year
                    month
                    day
                }
                siteUrl
                staff(sort: RELEVANCE, perPage: 5) {
                    edges {
                        role
                        node {
                            id
                            name {
                                full
                                native
                            }
                        }
                    }
                }
            }
        }
    """

    variables = {"search": title}

    async with semaphore:
        try:
            response = await client.post(
                ANILIST_URL,
                json={
                    "query": QUERY,
                    "variables": variables,
                },
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
            )
            response.raise_for_status()

            data = response.json()

        except httpx.HTTPStatusError as error:
            print(f"API error for: '{title}': {error.response.status_code}")

            return {
                "title": title,
                "lookup": {
                    "status": "lookup_failed",
                    "provider": "anilist",
                    "thumbnail": None,
                    "candidates": {},
                },
            }

        except (httpx.RequestError, ValueError) as error:
            print(f"Request failed for '{title}': {error}")

            return {
                "title": title,
                "lookup": {
                    "status": "lookup_failed",
                    "provider": "anilist",
                    "thumbnail": None,
                    "candidates": {},
                },
            }

    candidates = []

    anime_data = data.get("data", {}).get("Media")
    authors = [
        item.get("node", {}).get("name", {}).get("full")
        for item in anime_data.get("staff", {}).get("edges")
        if item.get("role") == "Original Creator"
    ]
    candidates = {
        "title": anime_data.get("title").get("english"),
        "authors": authors or ["Unknown"],
        "publishedDate": f"{anime_data.get("startDate").get("year")}",
        "categories": anime_data.get("genres"),
        "thumbnail": anime_data.get("coverImage").get("large"),
        "info_url": anime_data.get("siteUrl"),
        "description": anime_data.get("description"),
        "page_count": None,
    }

    if not candidates:

        return {
            "title": title,
            "lookup": {
                "status": "not_found",
                "provider": "anilist",
                "thumbnail": None,
                "candidates": {},
            },
        }

    # Keep candidates instead of automatically
    # accepting the first result.
    return {
        "title": title,
        "lookup": {
            "status": "review_required",
            "provider": "anilist",
            "thumbnail": None,
            "candidates": candidates,
        },
    }


async def main(titles, content_type):
    content_fetch_functions = {"anime": fetch_anime_info}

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
        {"title": "One Piece", "creator": None, "recommendation": False},
        {"title": "One Punch Man", "creator": None, "recommendation": False},
        {"title": "Gintama", "creator": None, "recommendation": False},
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

    result = asyncio.run(main(titles, "anime"))
    print(json.dumps(result, indent=4))
