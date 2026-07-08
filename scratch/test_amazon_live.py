import requests
from lxml import html

def test_amazon():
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
    print("Status Code:", response.status_code)
    print("HTML Length:", len(response.text))
    
    # Check if we got captcha blocked
    if "api-services-support@amazon.com" in response.text or "validatecaptcha" in response.text.lower():
        print("BLOCKED: Amazon served a CAPTCHA check page.")
        return
        
    tree = html.fromstring(response.text)
    
    # Let's count potential search items
    items = tree.xpath('//div[@data-component-type="s-search-result"]')
    print(f"Items found with component-type s-search-result: {len(items)}")
    
    # Try alternative search items xpath
    if len(items) == 0:
        items = tree.xpath('//div[contains(@class, "s-result-item")]')
        print(f"Alternative result-item divs: {len(items)}")
        
    for i, item in enumerate(items[:5], start=1):
        # Extract title
        titles = item.xpath('.//h2//span/text()') or item.xpath('.//span[contains(@class, "a-size-medium")]/text()')
        title = titles[0].strip() if titles else "No Title"
        
        # Extract price
        prices = item.xpath('.//span[@class="a-price-whole"]/text()')
        price = prices[0].strip() if prices else "No Price"
        
        print(f"Item {i}: Title: {title[:50]}... | Price: {price}")

test_amazon()
