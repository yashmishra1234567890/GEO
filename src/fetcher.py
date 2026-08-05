import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import time
import logging
from src.utils.url import normalize_url, validate_url
from src.config.constants import FETCH_TIMEOUT, MAX_RETRIES
from src.models import FetchResult

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1"
}

def get_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(HEADERS)
    
    retry_strategy = Retry(
        total=MAX_RETRIES,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session

def fetch_page(url: str, session: requests.Session = None) -> FetchResult:
    normalized_url = normalize_url(url)
    if not validate_url(normalized_url):
        return FetchResult(url=url, error="Invalid URL format")

    if session is None:
        session = get_session()

    try:
        start_time = time.time()
        response = session.get(normalized_url, timeout=FETCH_TIMEOUT, allow_redirects=True)
        response_time_ms = (time.time() - start_time) * 1000
        
        # Cloudflare / Bot Protection check
        if response.status_code in [403, 503] and "cloudflare" in response.text.lower():
            logger.warning(f"Access blocked by bot protection for {url}")
            return FetchResult(
                url=url, final_url=response.url, status_code=response.status_code,
                html=response.text, headers=dict(response.headers),
                error="Access blocked by bot protection",
                is_access_blocked=True, response_time_ms=response_time_ms
            )

        response.raise_for_status()
        
        content_type = response.headers.get('Content-Type', '')
        if 'text/html' not in content_type:
             return FetchResult(
                url=url, final_url=response.url, status_code=response.status_code,
                error=f"Invalid content type: {content_type}", response_time_ms=response_time_ms
            )

        return FetchResult(
            url=url, final_url=response.url, status_code=response.status_code,
            html=response.text, headers=dict(response.headers), response_time_ms=response_time_ms
        )

    except requests.exceptions.Timeout:
        logger.error(f"Timeout fetching {url}")
        return FetchResult(url=url, error="Request timed out")
    except requests.exceptions.ConnectionError:
        logger.error(f"Connection error for {url}")
        return FetchResult(url=url, error="Connection error")
    except requests.exceptions.HTTPError as e:
        logger.error(f"HTTP Error for {url}: {e}")
        status_code = e.response.status_code if e.response else None
        return FetchResult(url=url, status_code=status_code, error=f"HTTP Error: {e}")
    except Exception as e:
        logger.exception(f"Unexpected error fetching {url}")
        return FetchResult(url=url, error=f"Unexpected error: {str(e)}")