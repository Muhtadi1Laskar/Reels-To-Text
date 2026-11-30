from Database.db import get_connection

def intialize_database():
    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(""" 
                    CREATE TABLE IF NOT EXISTS accounts (
                        account_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        username VARCHAR(30) NOT NULL,
                        account_url TEXT NOT NULL,
                        website_url TEXT NOT NULL,

                        UNIQUE(username)
                    );
                """)

                cur.execute(""" 
                    CREATE TABLE IF NOT EXISTS videos (
                        video_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        account_id UUID NOT NULL
                            REFERENCES accounts(account_id)
                            ON DELETE CASCADE,
                        external_video_id VARCHAR(255) NOT NULL,
                        video_url TEXT NOT NULL,
                        created_at TIMESTAMPTZ DEFAULT NOW(),

                        UNIQUE(account_id, external_video_id)
                    );
                """)

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS recommendations (
                        recommendation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        video_id UUID NOT NULL
                            REFERENCES videos(video_id)
                            ON DELETE CASCADE,
                        title TEXT NOT NULL,
                        creator TEXT,
                        is_recommended BOOLEAN NOT NULL DEFAULT FALSE,
                        category VARCHAR(50)
                    );
                """)
            print("Database initialized successfully")
    finally:
        conn.close()

if __name__ == "__main__":
    intialize_database()