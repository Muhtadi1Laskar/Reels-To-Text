import json
import re
import ollama
from utils import generate_file_path, parse_file_name, write_json

# --------------------------------------------------
# TASK 1: EXTRACT TITLES
# --------------------------------------------------

SYSTEM_PROMPT = """
You extract book, comic, manga, anime, movie, and TV show titles from text.

Find every explicitly mentioned work.

For each work:
- Return only its actual title.
- Do not include the author's or director's name.
- If the text says "Dune by Frank Herbert", return "Dune".
- If the text says "I, Robot by Isaac Asimov", return "I, Robot".
- Do not invent titles.
- Do not extract plot descriptions or ordinary sentences.
- Do not exclude a title simply because it is mentioned rather than recommended.

Return JSON in this format:
{"items": ["Title 1", "Title 2"]}

Return an empty array only if no identifiable works are mentioned.
"""


FORMAT_SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {"type": "string"}
        }
    },
    "required": ["items"]
}

def clean_title(title):
    title = title.strip()

    # Remove creator attribution.
    # Example: "Dune by Frank Herbert" -> "Dune"
    title = re.split(
        r"\s+by\s+",
        title,
        maxsplit=1,
        flags=re.IGNORECASE
    )[0]

    # Remove surrounding quotation marks and trailing punctuation.
    title = title.strip().strip("\"'“”‘’")
    title = title.rstrip(".,:;!?")

    return title.strip()


def extract_recommendations(transcript):

    response = ollama.chat(
        model="qwen2.5:1.5b",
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
        options={
            "temperature": 0,
            "num_ctx": 4096,
            "num_predict": 256,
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

    titles = list(
        dict.fromkeys(
            # t.strip()
            clean_title(t)
            for t in data.get("items", [])
            if isinstance(t, str) and t.strip()
        )
    )

    titles = [title for title in titles if title]

    return [
        {
            "title": title,
            "creator": None,
            "recommendation": False
        }
        for title in titles
    ]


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
            "enum": [
                "book",
                "comic",
                "manga",
                "anime",
                "movie",
                "tv_show",
                "unknown"
            ]
        }
    },
    "required": ["video_type"]
}


def classify_video(transcript):

    response = ollama.chat(
        model="qwen2.5:1.5b",
        messages=[
            {
                "role": "system",
                "content": VIDEO_CLASSIFICATION_PROMPT
            },
            {
                "role": "user",
                "content": transcript
            }
        ],
        format=VIDEO_TYPE_SCHEMA,
        options={
            "temperature": 0,
            "num_ctx": 4096,
            "num_predict": 64
        }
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


# --------------------------------------------------
# TASK 3: COMBINE RESULTS
# --------------------------------------------------

def process_transcript(transcript):

    print("Extracting titles...")

    recommendations = extract_recommendations(transcript)

    print("Classifying video...")

    video_type = classify_video(transcript)

    result = {
        "video_type": video_type,
        "items": recommendations if recommendations is not None else []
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