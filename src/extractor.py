# Modified by Qwen
import json
import re
import logging
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
from src.models import PageData, ContactInfo, SchemaMarkup
from src.fetcher import FetchResult
from src.cleaner import clean_dom
from src.config.constants import MIN_PARAGRAPH_LENGTH, MAX_RAW_TEXT_LENGTH

logger = logging.getLogger(__name__)

def clean_text(text: str) -> str:
    if not text: return ""
    return re.sub(r'\s+', ' ', text).strip()

def extract_title(soup: BeautifulSoup) -> Optional[str]:
    if soup.title and soup.title.string:
        return clean_text(soup.title.string)
    og_title = soup.find('meta', property='og:title')
    if og_title and og_title.get('content'):
        return clean_text(og_title['content'])
    h1 = soup.find('h1')
    if h1:
        return clean_text(h1.get_text())
    return None

def extract_meta_description(soup: BeautifulSoup) -> Optional[str]:
    meta = soup.find('meta', attrs={'name': 'description'})
    if meta and meta.get('content'):
        return clean_text(meta['content'])
    og_desc = soup.find('meta', property='og:description')
    if og_desc and og_desc.get('content'):
        return clean_text(og_desc['content'])
    return None

def extract_headings(soup: BeautifulSoup) -> Dict[str, List[str]]:
    headings = {"h1": [], "h2": [], "h3": []}
    for tag in soup.find_all(['h1', 'h2', 'h3']):
        text = clean_text(tag.get_text())
        if text:
            headings[tag.name].append(text)
    return headings

def extract_paragraphs(soup: BeautifulSoup) -> List[str]:
    return [clean_text(p.get_text()) for p in soup.find_all('p') if len(clean_text(p.get_text())) > MIN_PARAGRAPH_LENGTH]

def extract_lists(soup: BeautifulSoup) -> List[List[str]]:
    lists = []
    for ul in soup.find_all(['ul', 'ol']):
        items = [clean_text(li.get_text()) for li in ul.find_all('li', recursive=False)]
        if items: lists.append(items)
    return lists

def extract_tables(soup: BeautifulSoup) -> List[List[List[str]]]:
    structured_tables = []
    for table in soup.find_all('table'):
        rows = []
        for tr in table.find_all('tr'):
            cells = [clean_text(cell.get_text()) for cell in tr.find_all(['th', 'td'])]
            if any(cells): rows.append(cells)
        if rows: structured_tables.append(rows)
    return structured_tables

def extract_schemas(soup: BeautifulSoup) -> List[SchemaMarkup]:
    schemas = []
    for script in soup.find_all('script', type='application/ld+json'):
        try:
            data = json.loads(script.string)
            items = data if isinstance(data, list) else [data]
            for item in items:
                if not isinstance(item, dict): continue
                if '@graph' in item:
                    for graph_item in item['@graph']:
                        if isinstance(graph_item, dict) and '@type' in graph_item:
                            schema_type = graph_item['@type']
                            if isinstance(schema_type, list): schema_type = schema_type[0]
                            schemas.append(SchemaMarkup(schema_type=schema_type, raw_data=graph_item))
                elif '@type' in item:
                    schema_type = item['@type']
                    if isinstance(schema_type, list): schema_type = schema_type[0]
                    schemas.append(SchemaMarkup(schema_type=schema_type, raw_data=item))
        except (json.JSONDecodeError, TypeError):
            continue
    return schemas

def extract_contact_info(soup: BeautifulSoup, raw_text: str) -> ContactInfo:
    email, phone = None, None
    
    mailto = soup.find('a', href=re.compile(r'^mailto:'))
    if mailto: email = mailto['href'].replace('mailto:', '').split('?')[0]
        
    tel = soup.find('a', href=re.compile(r'^tel:'))
    if tel: phone = tel['href'].replace('tel:', '')
        
    if not email or not phone:
        address_tag = soup.find('address')
        if address_tag:
            text = address_tag.get_text()
            if not email:
                m = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
                if m: email = m.group(0)
            if not phone:
                m = re.search(r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', text)
                if m: phone = m.group(0)
                
    if not email:
        m = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', raw_text)
        if m: email = m.group(0)
    if not phone:
        m = re.search(r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', raw_text)
        if m: phone = m.group(0)
        
    return ContactInfo(email=email, phone=phone)

def extract_meta_details(soup: BeautifulSoup) -> Dict[str, Optional[str]]:
    canonical = None
    link_canonical = soup.find('link', rel='canonical')
    if link_canonical and link_canonical.get('href'):
        canonical = link_canonical['href']
        
    language = None
    html_tag = soup.find('html')
    if html_tag and html_tag.get('lang'):
        language = html_tag['lang']
        
    return {"canonical_url": canonical, "language": language}

def extract_page_data(fetch_result: FetchResult) -> PageData:
    if fetch_result.error or not fetch_result.html:
        return PageData(
            url=fetch_result.url,
            is_access_blocked=fetch_result.is_access_blocked,
            error_message=fetch_result.error
        )

    soup = BeautifulSoup(fetch_result.html, 'lxml')
    
    # 1. Extract Schemas BEFORE cleaning DOM
    schemas = extract_schemas(soup)
    meta_details = extract_meta_details(soup)

    # 2. Clean DOM
    clean_soup = clean_dom(soup)

    # 3. Extract Content
    title = extract_title(clean_soup)
    meta_desc = extract_meta_description(clean_soup)
    headings = extract_headings(clean_soup)
    paragraphs = extract_paragraphs(clean_soup)
    lists = extract_lists(clean_soup)
    tables = extract_tables(clean_soup)
    
    raw_text = clean_text(clean_soup.get_text(separator=' '))
    word_count = len(raw_text.split())
    
    contact_info = extract_contact_info(clean_soup, raw_text)
    semantic_elements = [tag for tag in ['main', 'article', 'section'] if clean_soup.find(tag)]

    return PageData(
        url=fetch_result.final_url or fetch_result.url,
        title=title,
        meta_description=meta_desc,
        canonical_url=meta_details["canonical_url"],
        language=meta_details["language"],
        headings=headings,
        semantic_elements=semantic_elements,
        paragraphs=paragraphs,
        lists=lists,
        tables=tables,
        word_count=word_count,
        schemas=schemas,
        contact_info=contact_info,
        raw_text=raw_text[:MAX_RAW_TEXT_LENGTH]
    )