import requests
import urllib.parse
from lxml import html

def test():
    query = "smartphone under 20k site:amazon.in"
    encoded = urllib.parse.quote_plus(query)
    url = f"https://html.duckduckgo.com/html/?q={encoded}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    }
    
    response = requests.get(url, headers=headers, timeout=10)
    tree = html.fromstring(response.text)
    
    a_nodes = tree.xpath('//a')
    print("Total //a elements:", len(a_nodes))
    for i, a in enumerate(a_nodes[:40]):
        print(f"{i}. Text: {a.text_content().strip()[:40]} | Href: {a.get('href')}")

test()
