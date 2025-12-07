from typing import Dict, Any, TypedDict, List,Optional

class KYCFields(TypedDict):
    name: str
    unique_id_number: str
    dob: str


class KYCState(TypedDict, total=False):
    ws: any
    user_intent: Optional[str]
    exit: Optional[bool]
    go_back: Optional[bool]
    file_path: Optional[str]
    document_type: Optional[str]
    structured_json: Optional[KYCFields]
    retries: int
    next: str
