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
                        video_title TEXT,
                        account_id UUID NOT NULL
                            REFERENCES accounts(account_id)
                            ON DELETE CASCADE,
                        external_video_id VARCHAR(255) NOT NULL,
                        video_url TEXT NOT NULL,
                        thumbnail_url TEXT,
                        created_at TIMESTAMPTZ DEFAULT NOW(),
                        video_category VARCHAR(50),
                        embedded_url TEXT, 
                        key_takeaway TEXT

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
                        category VARCHAR(50),
                        status BOOL
                    );
                """)

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS external_metadata (
                        metadata_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        recommendation_id UUID NOT NULL
                            REFERENCES recommendations(recommendation_id)
                            ON DELETE CASCADE,
                        provider VARCHAR(50),
                        authors TEXT[],
                        categories TEXT[],
                        thumbnail TEXT,
                        info_url TEXT,
                        description TEXT,
                        published_date VARCHAR(20),
                        page_count INT,

                        UNIQUE(recommendation_id, provider)
                    )
                """)

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS processing_jobs (
                        job_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        reel_url TEXT NOT NULL,
                        status VARCHAR(30) NOT NULL DEFAULT 'pending',
                        github_run_id BIGINT,
                        error_message TEXT,
                        created_at TIMESTAMPTZ DEFAULT NOW(),
                        completed_at TIMESTAMPTZ 
                    )
                """)
            print("Database initialized successfully")
    finally:
        conn.close()

if __name__ == "__main__":
    intialize_database()