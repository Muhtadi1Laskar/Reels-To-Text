from Database.db import get_connection


def create_account(account_data):
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO accounts (
                        username,
                        account_url,
                        website_url
                    )
                    VALUES(%s, %s, %s)

                    ON CONFLICT (username)
                    DO UPDATE SET
                        account_url = EXCLUDED.account_url,
                        website_url = EXCLUDED.website_url
                    
                    RETURNING account_id;
                """,
                    (
                        account_data["account_name"],
                        account_data["account_url"],
                        account_data["website_url"],
                    ),
                )

                account_id = cur.fetchone()[0]

                return account_id
    finally:
        conn.close()
