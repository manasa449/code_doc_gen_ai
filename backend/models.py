from dataclasses import dataclass
from enum import Enum

class DocumentationType(Enum):
    """Enum for different types of code documentation."""
    COMMENTS = "COMMENTS"
    ERDIAGRAM = "ERDIAGRAM"
    FLOWCHART = "FLOWCHART"

@dataclass
class UserRequest:
    documentation_type: DocumentationType | str
    program_code: str
