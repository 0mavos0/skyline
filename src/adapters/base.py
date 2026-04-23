from typing import Optional, Dict, Any

class AdapterBase:
    def handle_line(self, line: str) -> Optional[Dict[str, Any]]:
        raise NotImplementedError
