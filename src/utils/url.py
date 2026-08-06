import re
from urllib.parse import urlparse, urlunparse


def normalize_url(url: str) -> str:
    """
    Normalize a URL by ensuring it has a scheme and removing trailing slashes.
    
    Args:
        url: The URL to normalize
        
    Returns:
        Normalized URL with https:// scheme
    """
    url = url.strip()
    
    # Add scheme if missing
    if not url.startswith(('http://', 'https://')):
        url = f'https://{url}'
    
    parsed = urlparse(url)
    
    # Remove trailing slashes from path (except for root)
    path = parsed.path.rstrip('/') or '/'
    
    # Reconstruct URL
    normalized = urlunparse((
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        path,
        parsed.params,
        parsed.query,
        parsed.fragment
    ))
    
    return normalized


def validate_url(url: str) -> bool:
    """
    Validate that a URL is well-formed and uses HTTP/HTTPS.
    
    Args:
        url: The URL to validate
        
    Returns:
        True if valid, False otherwise
    """
    try:
        parsed = urlparse(url)
        
        # Must have http or https scheme
        if parsed.scheme not in ('http', 'https'):
            return False
        
        # Must have a netloc (domain)
        if not parsed.netloc:
            return False
        
        # Basic domain validation
        domain = parsed.netloc.split(':')[0]  # Remove port if present
        if not re.match(r'^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', domain):
            return False
        
        return True
    except Exception:
        return False