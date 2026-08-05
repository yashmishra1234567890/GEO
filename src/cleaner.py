from bs4 import BeautifulSoup, Comment
import re

def clean_dom(soup: BeautifulSoup) -> BeautifulSoup:
    """Removes noise from DOM before text extraction."""
    # 1. Remove HTML comments
    for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
        comment.extract()
        
    # 2. Remove structural noise and scripts
    noisy_tags = ['script', 'style', 'noscript', 'nav', 'footer', 'header', 'aside', 'svg', 'path', 'iframe']
    for tag in soup.find_all(noisy_tags):
        tag.decompose()
        
    # 3. Remove common cookie banners / popups by class/id keywords
    noise_keywords = ['cookie', 'popup', 'modal', 'banner', 'newsletter', 'subscribe', 'consent']
    for tag in soup.find_all():
        classes = tag.get('class', [])
        tag_id = tag.get('id', '')
        
        class_str = ' '.join(classes).lower() if isinstance(classes, list) else str(classes).lower()
        id_str = str(tag_id).lower()
        
        if any(keyword in class_str or keyword in id_str for keyword in noise_keywords):
            tag.decompose()
            
    return soup