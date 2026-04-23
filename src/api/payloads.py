from typing import Dict, Any

def minimal_status_payload(message: str) -> Dict[str, Any]:
    return {"status": message}
