"""Sample data so the app is not empty on first run (local only; off online by default)."""

from typing import Any

# (name, phone, category_slug, village, experience_years or None, approval_status)
SEED_WORKERS: list[tuple[str, str, str, str, int | None, str]] = [
    ("Ramesh Babu", "9000000001", "electrician", "Tenali", 8, "approved"),
    ("Suresh Kumar", "9000000002", "electrician", "Guntur", 12, "approved"),
    ("Venkata Rao", "9000000003", "plumber", "Tenali", 15, "approved"),
    ("Srinivas Reddy", "9000000004", "plumber", "Mangalagiri", None, "approved"),
    ("Nagaraju", "9000000005", "carpenter", "Ponnur", 20, "approved"),
    ("Koteswara Rao", "9000000006", "carpenter", "Bapatla", 6, "approved"),
    ("Raju", "9000000007", "barber", "Tenali", 10, "approved"),
    ("Mahesh", "9000000008", "barber", "Guntur", 3, "approved"),
    ("Prasad", "9000000009", "painter", "Mangalagiri", 7, "approved"),
    ("Anil Kumar", "9000000010", "painter", "Ponnur", None, "approved"),
    ("Satyanarayana", "9000000011", "mechanic", "Bapatla", 25, "approved"),
    ("Ravi Teja", "9000000012", "mechanic", "Guntur", 4, "approved"),
    ("Lakshmi", "9000000013", "house-cleaning", "Tenali", 5, "approved"),
    ("Padmavathi", "9000000014", "house-cleaning", "Guntur", 2, "approved"),
    ("Kiran Kumar", "9000000015", "ac-repair", "Guntur", 9, "approved"),
    ("Sai Krishna", "9000000016", "ac-repair", "Mangalagiri", 1, "approved"),
    ("Gopi", "9000000017", "washing-machine-repair", "Tenali", 6, "approved"),
    ("Chandra Sekhar", "9000000018", "ro-repair", "Bapatla", 11, "approved"),
    ("Naveen", "9000000019", "ro-repair", "Ponnur", None, "approved"),
    ("Balaji", "9000000020", "other", "Mangalagiri", 14, "approved"),
    # Waiting for admin approval (no reviews).
    ("Durga Prasad", "9000000021", "electrician", "Ponnur", 3, "pending"),
    ("Siva Kumar", "9000000022", "plumber", "Bapatla", None, "pending"),
    ("Anjaneyulu", "9000000023", "carpenter", "Tenali", 12, "pending"),
    ("Padma", "9000000024", "house-cleaning", "Guntur", 4, "pending"),
    ("Mahesh Babu", "9000000025", "ac-repair", "Mangalagiri", 6, "pending"),
    ("Kondaiah", "9000000026", "barber", "Ponnur", 20, "pending"),
    ("Ravi Teja", "9000000027", "washing-machine-repair", "Bapatla", None, "pending"),
    ("Lakshmi Narayana", "9000000028", "painter", "Tenali", 9, "pending"),
]

# (worker index in SEED_WORKERS, rating, comment, customer_name)
SEED_REVIEWS: list[tuple[int, int, str, str]] = [
    (0, 5, "Very good work. Came on time.", "Sita"),
    (0, 4, "మంచి పని చేశారు", "Rajesh"),
    (0, 5, "Fixed fan quickly", ""),
    (1, 4, "Good electrician", "Hari"),
    (1, 3, "Work ok, little late", ""),
    (2, 5, "చాలా బాగా చేశారు", "Lakshmi"),
    (2, 5, "Pipe leak fixed fast", "Murali"),
    (2, 4, "Fair price", ""),
    (3, 3, "Okay work", "Kumar"),
    (4, 5, "Beautiful door work", "Anitha"),
    (4, 4, "మంచి వడ్రంగి", ""),
    (5, 4, "Good and honest", "Ramu"),
    (6, 5, "Nice haircut", "Vijay"),
    (6, 4, "బాగుంది", ""),
    (7, 3, "Average", "Teja"),
    (8, 5, "House looks new now", "Sarada"),
    (8, 4, "Good colours, clean work", ""),
    (9, 2, "Took too many days", "Ravi"),
    (10, 5, "Best mechanic in Bapatla", "Srinu"),
    (10, 5, "బైక్ బాగా రిపేర్ చేశారు", ""),
    (11, 4, "Good service", "Pavan"),
    (12, 5, "Very clean work, polite", "Kavitha"),
    (12, 4, "ఇల్లు శుభ్రంగా ఉంది", ""),
    (13, 3, "Okay", "Rani"),
    (14, 5, "AC cooling is good now", "Naresh"),
    (14, 4, "Came same day", ""),
    (15, 2, "Problem came back", "Mohan"),
    (16, 4, "Washing machine working fine", "Swathi"),
    (17, 5, "నీరు బాగా వస్తుంది", "Ramana"),
    (19, 4, "Helpful person", ""),
]


def seed_if_empty(conn: Any) -> None:
    """Insert sample workers and reviews only when the workers table is empty."""
    count = conn.execute("SELECT COUNT(*) FROM workers").fetchone()[0]
    if count:
        return

    worker_ids: list[int] = []
    for name, phone, category_slug, village, experience, status in SEED_WORKERS:
        cur = conn.execute(
            "INSERT INTO workers "
            "(name, phone, category_slug, village, experience_years, approval_status) "
            "VALUES (?, ?, ?, ?, ?, ?) RETURNING id",
            (name, phone, category_slug, village, experience, status),
        )
        worker_ids.append(int(cur.fetchone()[0]))

    for n, (worker_index, rating, comment, customer_name) in enumerate(SEED_REVIEWS, start=1):
        conn.execute(
            "INSERT INTO reviews (worker_id, rating, comment, customer_name, device_id) "
            "VALUES (?, ?, ?, ?, ?)",
            (worker_ids[worker_index], rating, comment, customer_name, f"seed-{n}"),
        )
    conn.commit()
