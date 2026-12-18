import json
import re
import ollama
from utils import generate_file_path, parse_file_name, write_json

# --------------------------------------------------
# TASK 1: EXTRACT TITLES
# --------------------------------------------------


SYSTEM_PROMPT = """
You extract book, comic, manga, anime, movie, and TV show titles from a transcript.

Extract every work explicitly named in the transcript.

Rules:
- Use only the transcript as the source of titles and creators.
- Return the complete title of each work.
- Do not include the creator's name in the title.
- Return the creator separately if explicitly mentioned.
- Do not guess missing titles or creators.
- Do not extract plot descriptions or ordinary sentences.
- Do not split a single title into multiple works.
- Include works mentioned for comparison, even if they are not recommended.
- Return each work only once.

Return only a JSON object with an "items" array.
Each item must contain "title" and "creator".
"""

FORMAT_SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "creator": {"type": ["string", "null"]},
                },
                "required": ["title", "creator"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["items"],
    "additionalProperties": False,
}


def clean_title(title):
    title = title.strip()

    # Remove creator attribution.
    # Example: "Dune by Frank Herbert" -> "Dune"
    title = re.split(r"\s+by\s+", title, maxsplit=1, flags=re.IGNORECASE)[0]

    # Remove surrounding quotation marks and trailing punctuation.
    title = title.strip().strip("\"'“”‘’")
    title = title.rstrip(".,:;!?")

    return title.strip()


def extract_recommendations(transcript):

    response = ollama.chat(
        model="qwen3:4b",  # qwen2.5:1.5b
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "Extract explicitly named works from this transcript:\n\n"
                    f"{transcript}\n\n"
                    'Return {"items": ["Exact title as mentioned", ...]}.\n'
                    "Use the exact title as mentioned in the transcript.\n"
                    "Return an empty items array if no identifiable works are mentioned."
                ),
            },
        ],
        format=FORMAT_SCHEMA,
        think=False,
        options={
            "temperature": 0,
            "num_ctx": 4096,
            "num_predict": 600,
            "repeat_penalty": 1.2,
            "repeat_last_n": 128,
        },
    )

    content = response.message.content

    if response.done_reason == "length":
        print("Title extraction output truncated!")
        print("Prompt tokens:", response.prompt_eval_count)
        print("Generated tokens:", response.eval_count)
        return None

    try:
        data = json.loads(content)

    except json.JSONDecodeError as error:
        print("Title extraction JSON parsing failed!")
        print("Error:", error)
        print("Response:", repr(content))
        return None

    final_result = []
    extracted_data = data.get("items") or None

    if extracted_data:
        for item in extracted_data:
            title = item.get("title")
            creator = (item.get("creator") or "").strip()

            cleaned_title = clean_title(title)

            if not creator:
                creator = None

                print("Author: ", creator)

            final_result.append(
                {
                    "title": cleaned_title, 
                    "creator": creator, 
                    "recommendation": False
                }
            )

    return final_result


# --------------------------------------------------
# TASK 2: CLASSIFY VIDEO
# --------------------------------------------------

VIDEO_CLASSIFICATION_PROMPT = """
Classify the main subject of this video transcript.

Choose exactly ONE category:

- book
- comic
- manga
- anime
- movie
- tv_show
- unknown

Definitions:
- book: Written books, novels, and literature.
- comic: Western comics and graphic novels.
- manga: Japanese comics and manga.
- anime: Japanese animated movies or series.
- movie: Live-action or animated films that are not primarily anime.
- tv_show: Television series.
- mixed: The video substantially covers multiple categories.
- unknown: The main subject cannot be determined.

Rules:
1. Classify what the creator is primarily recommending or discussing.
2. Ignore unrelated mentions and passing references.
3. Do not confuse manga with anime.
4. Do not confuse comics with manga.
5. If several works belong to the same category, return that category.
6. Return unknown rather than guessing.

Return JSON only:
{"video_type": "book"}
"""


VIDEO_TYPE_SCHEMA = {
    "type": "object",
    "properties": {
        "video_type": {
            "type": "string",
            "enum": ["book", "comic", "manga", "anime", "movie", "tv_show", "unknown"],
        }
    },
    "required": ["video_type"],
}


def classify_video(transcript):

    response = ollama.chat(
        model="qwen2.5:1.5b",
        messages=[
            {"role": "system", "content": VIDEO_CLASSIFICATION_PROMPT},
            {"role": "user", "content": transcript},
        ],
        # think=False,
        format=VIDEO_TYPE_SCHEMA,
        options={"temperature": 0, "num_ctx": 4096, "num_predict": 64},
    )

    content = response.message.content

    if response.done_reason == "length":
        print("Video classification output truncated!")
        return "unknown"

    try:
        data = json.loads(content)
        return data["video_type"]

    except (json.JSONDecodeError, KeyError):
        print("Video classification failed!")
        print("Response:", repr(content))
        return "unknown"


KEY_TAKEAWAY_PROMPT = """
You are a concise content summarization assistant.

Your task is to summarize a social media video containing recommendations.

You will receive:
1. A video transcript.
2. A list of works extracted from the video.

Instructions:
- Summarize the main subject or theme of the video.
- Identify a common characteristic or connection between the recommendations when clearly supported by the transcript.
- Focus on what makes the recommendations interesting as a collection.
- Use simple, natural language.
- Write no more than 2-3 short sentences.
- Do not describe every recommendation individually.
- Do not invent themes, connections, or information.
- Do not make assumptions based only on the titles.
- If the transcript does not provide enough information to identify a common theme, simply describe what the video recommends.
- Do not include introductory phrases such as "This video is about".
- Return an empty string if the available information is insufficient to generate a meaningful takeaway.
- Only mention works included in the EXTRACTED WORKS list.
- Do not introduce additional titles, authors, or series.
- Do not correct, expand, or replace extracted titles.
- If the transcript mentions works missing from the extracted list, ignore them.
- The extracted works list is the authoritative source for identifying titles.

Return only the requested JSON object.
"""

KEY_TAKEAWAY_SCHEMA = {
    "type": "object",
    "properties": {
        "key_takeaway": {
            "type": "string",
        }
    },
    "required": ["key_takeaway"],
    "additionalProperties": False,
}


def get_key_takeaways(transcript, items):
    user_prompt = f"""
VIDEO TRANSCRIPT:
{transcript or "Not available."}

EXTRACTED WORKS:
{json.dumps(items, ensure_ascii=False)}
"""

    response = ollama.chat(
        model="qwen2.5:1.5b",
        messages=[
            {"role": "system", "content": KEY_TAKEAWAY_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        format=KEY_TAKEAWAY_SCHEMA,
        options={
            "temperature": 0,
            "num_ctx": 4096,
            "num_predict": 150,
            "repeat_penalty": 1.2,
            "repeat_last_n": 128,
        },
    )

    content = response.message.content

    try:
        result = json.loads(content)
        return result.get("key_takeaway", "").strip()
    except (json.JSONDecodeError, AttributeError):
        return ""


# --------------------------------------------------
# TASK 3: COMBINE RESULTS
# --------------------------------------------------

def process_transcript(transcript):

    print("Extracting titles...")

    recommendations = extract_recommendations(transcript)

    print("Classifying video...")

    video_type = classify_video(transcript)

    key_takeway = get_key_takeaways(transcript, recommendations)

    result = {
        "video_type": video_type,
        "items": recommendations if recommendations is not None else [],
        "key_takeaway": key_takeway,
    }

    return result


def read_files(path):
    with open(path, "r", encoding="utf-8") as file:
        return file.read()


if __name__ == "__main__":
    file_name, url = parse_file_name()

    # The full path of the sub-folder inside
    # the "output-results" to store everything related to the video
    # Exmaple: output-results/book-recs/transcription.txt
    transcript_file_path = f"{file_name}/transcription.txt"
    result_folder_path = generate_file_path("output-results", transcript_file_path)

    transcript = read_files(result_folder_path)

    # results = extract_recommendations(transcript)
    results = process_transcript(transcript)

    if results is not None:
        result_json_path = f"{file_name}/result.json"
        result_folder_path = generate_file_path("output-results", result_json_path)

        write_json(result_folder_path, results)

    print(json.dumps(results, indent=4, ensure_ascii=False))
