# app/services/parser.py

from typing import Dict, Any, List


def extract_fields(
    api_response: Dict[str, Any],
    fields: List[str]
) -> Dict[str, Any]:

    extracted = {}

    for field in fields:
        extracted[field] = api_response.get(field, "Not Available")

    return extracted