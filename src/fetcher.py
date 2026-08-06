import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import time
import logging
import re
from src.utils.url import normalize_url, validate_url
from src.config.constants import FETCH_TIMEOUT, MAX_RETRIES, ALLOWED_CONTENT_TYPES, MAX_REDIRECTS
from src.models import FetchResult

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Cache-Control": "max-age=0"
}

def get_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(HEADERS)
    
    retry_strategy = Retry(
        total=MAX_RETRIES,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        raise_on_status=False
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session

def _is_cloudflare_challenge(response: requests.Response) -> bool:
    """Detect Cloudflare challenge pages by headers and content patterns."""
    server = response.headers.get('Server', '').lower()
    if 'cloudflare' in server:
        return True
    
    text_lower = response.text.lower()
    if 'just a moment...' in text_lower or 'checking your browser' in text_lower:
        return True
    
    if 'cf_chl_opt' in text_lower or 'jschl_vc' in text_lower:
        return True
    
    return False

def _is_valid_content_type(content_type: str) -> bool:
    """Validate that response is HTML content."""
    if not content_type:
        return False
    
    base_type = content_type.split(';')[0].strip().lower()
    
    if ALLOWED_CONTENT_TYPES:
        return base_type in ALLOWED_CONTENT_TYPES
    
    return 'text/html' in base_type

def _is_retryable_error(error_msg: str) -> bool:
    """Determine if an error is temporary and worth retrying."""
    if not error_msg:
        return False
    
    error_lower = error_msg.lower()
    
    retryable_keywords = [
        'timeout', 'connection', 'server error', '500', '502', 
        '503', '504', 'retry', 'temporary', 'dns'
    ]
    
    return any(keyword in error_lower for keyword in retryable_keywords)

def fetch_page(url: str, session: requests.Session = None) -> FetchResult:
    normalized_url = normalize_url(url)
    if not validate_url(normalized_url):
        logger.error(f"Invalid URL format: {url}")
        return FetchResult(url=url, error="Invalid URL format")

    if session is None:
        session = get_session()

    try:
        start_time = time.time()
        
        if len(session.get_redirect_cache()) > MAX_REDIRECTS if hasattr(session, 'get_redirect_cache') else False:
            pass
        
        response = session.get(
            normalized_url, 
            timeout=FETCH_TIMEOUT, 
            allow_redirects=True,
            stream=False
        )
        response_time_ms = (time.time() - start_time) * 1000
        
        redirect_count = len(response.history)
        if redirect_count > MAX_REDIRECTS:
            logger.warning(f"Too many redirects ({redirect_count}) for {url}")
            return FetchResult(
                url=url, final_url=response.url, status_code=response.status_code,
                error=f"Too many redirects ({redirect_count})",
                response_time_ms=response_time_ms
            )
        
        if response.status_code == 404:
            logger.info(f"Page not found: {url}")
            return FetchResult(
                url=url, final_url=response.url, status_code=404,
                error="Page not found (404)", response_time_ms=response_time_ms
            )
        
        if response.status_code == 403:
            if _is_cloudflare_challenge(response):
                logger.warning(f"Cloudflare challenge detected for {url}")
                return FetchResult(
                    url=url, final_url=response.url, status_code=403,
                    html=response.text, headers=dict(response.headers),
                    error="Access blocked by Cloudflare protection",
                    is_access_blocked=True, response_time_ms=response_time_ms
                )
            logger.warning(f"Access forbidden (403) for {url}")
            return FetchResult(
                url=url, final_url=response.url, status_code=403,
                error="Access forbidden (403)", response_time_ms=response_time_ms
            )
        
        if response.status_code >= 500:
            logger.error(f"Server error ({response.status_code}) for {url}")
            return FetchResult(
                url=url, final_url=response.url, status_code=response.status_code,
                error=f"Server error ({response.status_code})",
                response_time_ms=response_time_ms
            )
        
        response.raise_for_status()
        
        content_type = response.headers.get('Content-Type', '')
        if not _is_valid_content_type(content_type):
            logger.warning(f"Invalid content type '{content_type}' for {url}")
            return FetchResult(
                url=url, final_url=response.url, status_code=response.status_code,
                error=f"Invalid content type: {content_type}",
                response_time_ms=response_time_ms
            )

        if not response.text or len(response.text.strip()) == 0:
            logger.warning(f"Empty response body for {url}")
            return FetchResult(
                url=url, final_url=response.url, status_code=response.status_code,
                error="Empty response body", response_time_ms=response_time_ms
            )

        logger.info(f"Successfully fetched {url} ({len(response.text)} bytes)")
        return FetchResult(
            url=url, final_url=response.url, status_code=response.status_code,
            html=response.text, headers=dict(response.headers),
            response_time_ms=response_time_ms
        )

    except requests.exceptions.Timeout:
        logger.error(f"Timeout fetching {normalized_url}")
        return FetchResult(url=url, error="Request timed out")
    except requests.exceptions.TooManyRedirects:
        logger.error(f"Too many redirects for {normalized_url}")
        return FetchResult(url=url, error="Too many redirects")
    except requests.exceptions.InvalidURL:
        logger.error(f"Invalid URL: {normalized_url}")
        return FetchResult(url=url, error="Invalid URL")
    except requests.exceptions.ConnectionError as e:
        logger.error(f"Connection error for {normalized_url}: {e}")
        return FetchResult(url=url, error="Connection failed")
    except requests.exceptions.SSLError as e:
        logger.error(f"SSL error for {normalized_url}: {e}")
        return FetchResult(url=url, error="SSL certificate error")
    except requests.exceptions.HTTPError as e:
        logger.error(f"HTTP Error for {normalized_url}: {e}")
        status_code = e.response.status_code if e.response else None
        return FetchResult(url=url, status_code=status_code, error=f"HTTP Error: {e}")
    except Exception as e:
        logger.exception(f"Unexpected error fetching {normalized_url}")
        return FetchResult(url=url, error=f"Unexpected error: {str(e)}")