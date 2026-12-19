from Database.db import get_connection


def save_video(account_id, video_metadata, recommendations, external_metadata):

    external_data = external_metadata.get("items", []) or []
    key_takeaway = recommendations.get("key_takeway") or ""
    video_type_to_status_map = {
        "book": "to_read",
        "movie": "watch",
        "comic": "to_read",
        "anime": "watch",
        "manga": "to_read"
    }

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    INSERT INTO videos (
                        account_id,
                        external_video_id,
                        video_url,
                        video_title,
                        thumbnail_url,
                        video_category,
                        embedded_url,
                        key_takeaway
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)

                    ON CONFLICT (account_id, external_video_id)
                    DO UPDATE SET
                        video_url = EXCLUDED.video_url,
                        video_title = EXCLUDED.video_title,
                        thumbnail_url = EXCLUDED.thumbnail_url,
                        video_category = EXCLUDED.video_category,
                        embedded_url = EXCLUDED.embedded_url,
                        key_takeaway = EXCLUDED.key_takeaway

                    RETURNING video_id;
                """,
                    (
                        account_id,
                        video_metadata["video_id"],
                        video_metadata["video_url"],
                        video_metadata["video_title"],
                        video_metadata["thumbnail_url"],
                        recommendations["video_type"],
                        video_metadata["embedded_url"], 
                        recommendations["key_takeaway"]
                    ),
                )

                video_id = cur.fetchone()[0]

                cur.execute(
                    """
                    DELETE FROM recommendations
                    WHERE video_id = %s;
                """,
                    (video_id,),
                )

                items = recommendations.get("items", [])
                video_type = recommendations.get("video_type", None)
                status = video_type_to_status_map[video_type.stripe()]

                for item in items:
                    cur.execute("""
                        INSERT INTO recommendations (
                            video_id,
                            title,
                            creator,
                            is_recommended,
                            category,
                            status
                        )
                        VALUES (%s, %s, %s, %s, %s, %s)

                        RETURNING recommendation_id;
                    """,
                        (
                            video_id,
                            item["title"],
                            item.get("creator"),
                            item.get("recommendation", False),
                            video_type,
                            status
                        ),
                    )

                    recommendation_id = cur.fetchone()[0]

                    for data in external_data:
                        if data.get("title") == item.get("title"):
                            lookup_data = data.get("lookup")
                            candidates = lookup_data.get("candidates")

                            cur.execute("""
                                INSERT INTO external_metadata (
                                    recommendation_id,
                                    provider,
                                    authors,
                                    categories,
                                    thumbnail,
                                    info_url,
                                    description,
                                    published_date,
                                    page_count
                                )
                                VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """, 
                                (
                                    recommendation_id,
                                    lookup_data.get("provider"),
                                    candidates.get("authors"),
                                    candidates.get("categories"),
                                    candidates.get("thumbnail"),
                                    candidates.get("info_url"),
                                    candidates.get("description"),
                                    candidates.get("publishedDate"),
                                    candidates.get("page_count")
                                )
                            )

                return video_id

    finally:
        conn.close()
