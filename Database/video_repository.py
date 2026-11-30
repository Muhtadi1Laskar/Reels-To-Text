from Database.db import get_connection


def save_video(account_id, video_metadata, recommendations):

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    INSERT INTO videos (
                        account_id,
                        external_video_id,
                        video_url
                    )
                    VALUES (%s, %s, %s)

                    ON CONFLICT (account_id, external_video_id)
                    DO UPDATE SET
                        video_url = EXCLUDED.video_url

                    RETURNING video_id;
                """,
                    (
                        account_id,
                        video_metadata["video_id"],
                        video_metadata["video_url"],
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

                for item in items:
                    cur.execute("""
                        INSERT INTO recommendations (
                            video_id,
                            title,
                            creator,
                            is_recommended,
                            category
                        )
                        VALUES (%s, %s, %s, %s, %s);
                    """,
                        (
                            video_id,
                            item["title"],
                            item.get("creator"),
                            item.get("recommendation", False),
                            video_type
                        ),
                    )

                return video_id

    finally:
        conn.close()
