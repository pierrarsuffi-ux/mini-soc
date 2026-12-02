"""Calcule les features (caractéristiques) de chaque connexion pour le Machine Learning."""

import duckdb

from ingest import DB_FILE

FEATURES_QUERY = """
CREATE OR REPLACE TABLE features AS
SELECT
    timestamp,
    username,
    source_ip,
    event,
    label,
    EXTRACT(hour FROM timestamp) AS hour,
    CASE WHEN event = 'login_failed' THEN 1 ELSE 0 END AS is_failed,
    COUNT(*) FILTER (WHERE event = 'login_failed') OVER last_5_min AS ip_recent_fails,
    COUNT(DISTINCT username) OVER last_5_min AS ip_recent_usernames,
    CASE
        WHEN ROW_NUMBER() OVER (PARTITION BY username, source_ip ORDER BY timestamp) = 1
        THEN 1 ELSE 0
    END AS is_new_ip_for_user
FROM raw_logs
WINDOW last_5_min AS (
    PARTITION BY source_ip
    ORDER BY timestamp
    RANGE BETWEEN INTERVAL 5 MINUTES PRECEDING AND CURRENT ROW
    EXCLUDE CURRENT ROW
)
ORDER BY timestamp
"""


def main():
    with duckdb.connect(DB_FILE) as con:
        con.execute(FEATURES_QUERY)
        nb_rows = con.execute("SELECT COUNT(*) FROM features").fetchone()[0]

    print(f"{nb_rows} lignes dans la table features de {DB_FILE}")


if __name__ == "__main__":
    main()