import requests
import urllib.parse
from lxml import html

def search_google(query):
    encoded = urllib.parse.quote_plus(query)
    url = f"https://www.google.com/search?q={encoded}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9"
    }
    
    response = requests.get(url, headers=headers, timeout=10)
    tree = html.fromstring(response.text)
    
    # Google Search result blocks
    # Modern Google desktop layout: search results are inside div.g
    results = []
    for g in tree.xpath('//div[@class="g"]'):
        # Link and Title
        anchors = g.xpath('.//a')
        if not anchors:
            continue
        link = anchors[0].get('href')
        
        # Heading text
        headings = g.xpath('.//h3')
        if not headings:
            continue
        title = headings[0].text_content()
        
        # Snippet/Description text
        snippet_nodes = g.xpath('.//div[contains(@style, "-webkit-line-clamp")]') or g.xpath('.//span')
        snippet = snippet_nodes[0].text_content() if snippet_nodes else ""
        
        if link and title and link.startswith("http"):
            results.append({
                "title": title,
                "link": link,
                "snippet": snippet
            })
            
    # Try backup xpath for simple mobile layout if desktop layout div.g fails
    if not results:
        for a in tree.xpath('//a'):
            href = a.get('href', '')
            # Filter standard google internal urls
            if href.startswith('/url?q='):
                clean_url = href.split('/url?q=')[1].split('&')[0]
                clean_url = urllib.parse.unquote(clean_url)
                h3 = a.xpath('.//h3')
                if h3 and clean_url.startswith('http'):
                    results.append({
                        "title": h3[0].text_content(),
                        "link": clean_url,
                        "snippet": ""
                    })
                    
    return results[:8] # return top 8 results

if __name__ == "__main__":
    q = "phone under 20k site:amazon.in OR site:flipkart.com OR site:samsung.com"
    print(f"Searching: {q}")
    res = search_google(q)
    for i, r in enumerate(res, start=1):
        print(f"\n{i}. Title: {r['title']}\n   Link: {r['link']}\n   Snippet: {r['snippet']}")
