import requests
import urllib.parse
from lxml import html

def search_ddg(query):
    encoded = urllib.parse.quote_plus(query)
    url = f"https://html.duckduckgo.com/html/?q={encoded}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    }
    
    response = requests.get(url, headers=headers, timeout=10)
    print("Status:", response.status_code)
    print("Length:", len(response.text))
    
    tree = html.fromstring(response.text)
    
    # DuckDuckGo HTML results are inside class="result" divs
    results = []
    for r in tree.xpath('//div[contains(@class, "result")]'):
        # Title and URL are in class="result__title" containing an <a> tag
        title_nodes = r.xpath('.//a[contains(@class, "result__url")]')
        if not title_nodes:
            continue
        title = title_nodes[0].text_content().strip()
        link = title_nodes[0].get('href')
        
        # Snippet is in class="result__snippet"
        snippet_nodes = r.xpath('.//a[contains(@class, "result__snippet")]')
        snippet = snippet_nodes[0].text_content().strip() if snippet_nodes else ""
        
        # Clean the link if it redirects through duckduckgo
        if link and '/l/?kh=' in link:
            # e.g., /l/?kh=-1&uddg=https%3A%2F%2Fwww.amazon.in%2F...
            try:
                parsed = urllib.parse.urlparse(link)
                queries = urllib.parse.parse_qs(parsed.query)
                if 'uddg' in queries:
                    link = queries['uddg'][0]
            except Exception:
                pass
                
        if link and title and link.startswith("http"):
            results.append({
                "title": title,
                "link": link,
                "snippet": snippet
            })
            
    return results

if __name__ == "__main__":
    q = "smartphone under 20k site:amazon.in OR site:flipkart.com"
    print(f"Searching DuckDuckGo for: {q}")
    res = search_ddg(q)
    print(f"Total results: {len(res)}")
    for i, r in enumerate(res[:10], start=1):
        print(f"\n{i}. Title: {r['title']}\n   Link: {r['link']}\n   Snippet: {r['snippet']}")
