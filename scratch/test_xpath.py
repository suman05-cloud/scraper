import requests
from lxml import html

def test_xpaths():
    url = "https://www.amazon.in/s?k=phone+under+20k"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Referer": "https://www.google.com/",
        "Connection": "keep-alive"
    }
    
    response = requests.get(url, headers=headers, timeout=10)
    tree = html.fromstring(response.text)
    
    items = tree.xpath('//div[@data-component-type="s-search-result"]')
    print(f"Cards found: {len(items)}")
    
    for i, item in enumerate(items[:3], start=1):
        print(f"\n--- Card {i} ---")
        
        # Test original Title XPath
        orig_titles = item.xpath(".//span[contains(@class, 'a-size-medium') or contains(@class, 'a-size-base-plus')]/text()")
        print("Original Title XPath result:", orig_titles)
        
        # Test original Price XPath
        orig_prices = item.xpath(".//span[@class='a-price-whole']/text()")
        print("Original Price XPath result:", orig_prices)
        
        # Test original Link XPath
        orig_links = item.xpath(".//a[contains(@class, 'a-link-normal') and not(contains(@class, 's-no-outline'))]/@href")
        print("Original Link XPath result:", orig_links)
        
        # Test original Rating XPath
        orig_ratings = item.xpath(".//span[contains(@class, 'a-icon-alt')]/text()")
        print("Original Rating XPath result:", orig_ratings)

test_xpaths()
