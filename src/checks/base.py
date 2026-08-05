from abc import ABC, abstractmethod
from typing import List, Optional
from src.models import CategoryType, PageData, Finding


class BaseCheck(ABC):
    """Base class for all GEO Auditor checks."""
    
    name: str
    version: str
    description: str
    category: CategoryType
    raw_html: Optional[str]
    images: List[str]
    
    @abstractmethod
    def run(self, pages: List[PageData]) -> List[Finding]:
        """
        Analyze neutral PageData and return judgments (Findings).
        """
        pass