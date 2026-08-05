import os
import json
from src.models import AuditResult

def export_json(audit: AuditResult, output_dir: str = "output/reports") -> str:
    os.makedirs(output_dir, exist_ok=True)
    safe_url = audit.url.replace("https://", "").replace("http://", "").replace("/", "_").strip("_")
    filename = f"GEO_Audit_{safe_url}_{audit.timestamp.strftime('%Y%m%d_%H%M')}_raw.json"
    filepath = os.path.join(output_dir, filename)
    
    # Pydantic V2 method
    json_data = audit.model_dump_json(indent=2)
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(json_data)
        
    return filepath