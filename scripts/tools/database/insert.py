# src/tools/database/insert.py
def insert_to_db(document: dict, collection_name: str = "kyc_data"):
    """
    Stub for DB insertion. Replace with actual DB code (pymongo, motor, etc).
    Returns True on success.
    """
    # For demonstration, just print and return True
    print(f"[DB] insert into {collection_name}: {document}")
    return True
