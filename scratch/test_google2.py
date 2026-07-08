import requests
import urllib.parse
from lxml import html

def test():
    query = "phone under 20k site:amazon.in"
    encoded = urllib.parse.quote_plus(query)
    url = f"https://www.google.com/search?q={encoded}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    }
    
    response = requests.get(url, headers=headers, timeout=10)
    print("Status:", response.status_code)
    print("Length:", len(response.text))
    
    tree = html.fromstring(response.text)
    
    # Let's inspect some links and titles
    all_links = []
    for a in tree.xpath('//a'):
        href = a.get('href', '')
        text = a.text_content().strip()
        if href.startswith('http') or '/url?' in href:
            all_links.append((text, href))
            
    print("\nTotal links found:", len(all_links))
    print("First 20 links:")
    for text, href in all_links[:20]:
        print(f"Text: {text} | Href: {href}")

test()
