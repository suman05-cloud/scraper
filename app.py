import os
import re
import json
import urllib.parse
import logging
import requests
from typing import List, Dict, Any
from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from openai import OpenAI

# ScraperAI imports
from scraperai import Scraper, SeleniumCrawler, RequestsCrawler
from scraperai.models import ScraperConfig, WebpageFields, StaticField, WebpageType, CatalogItem, Pagination

# Initialize Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("shopping-chatbot")

# Load environment variables
load_dotenv()

app = FastAPI(title="AI Shopping Suggestion Chatbot")

@app.get("/api/status")
async def get_status():
    provider = os.getenv("LLM_PROVIDER", "openrouter").lower()
    if provider == "ollama":
        return {
            "key_configured": True,
            "provider": "ollama",
            "model": os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
        }
    else:
        api_key = os.getenv("OPENROUTER_API_KEY")
        is_set = bool(api_key and "your_openrouter_api_key" not in api_key)
        return {
            "key_configured": is_set,
            "provider": "openrouter",
            "model": os.getenv("OPENROUTER_MODEL", "google/gemma-2-9b-it:free")
        }


# Helper to fetch OpenRouter or Ollama configuration
def get_ai_client():
    provider = os.getenv("LLM_PROVIDER", "openrouter").lower()
    
    if provider == "ollama":
        base_url = os.getenv("OLLAMA_API_BASE", "http://localhost:11434/v1")
        model = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
        client = OpenAI(
            base_url=base_url,
            api_key="ollama",  # Ollama does not require key, but SDK expects string
        )
        return client, model
    else:
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key or "your_openrouter_api_key" in api_key:
            return None, None
        
        model = os.getenv("OPENROUTER_MODEL", "google/gemma-2-9b-it:free")
        client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
        )
        return client, model


# Dynamic mock data generator for fallback
def get_mock_products(query: str) -> List[Dict[str, Any]]:
    query_lower = query.lower()
    
    # Generate database of mock products based on search term
    if "phone" in query_lower or "mobile" in query_lower or "smartphone" in query_lower:
        return [
            {
                "title": "OnePlus Nord CE4 Lite 5G (Super Silver, 8GB RAM, 128GB Storage)",
                "price": "19,999",
                "rating": "4.2 out of 5 stars",
                "link": "https://www.amazon.in/dp/B0D5Y1Y7M1",
                "source": "Amazon (Simulated)"
            },
            {
                "title": "Redmi Note 13 5G (Prism Gold, 6GB RAM, 128GB Storage)",
                "price": "16,999",
                "rating": "4.1 out of 5 stars",
                "link": "https://www.amazon.in/dp/B0CQPH1H5B",
                "source": "Amazon (Simulated)"
            },
            {
                "title": "iQOO Z9x 5G (Tornado Green, 6GB RAM, 128GB Storage)",
                "price": "14,499",
                "rating": "4.3 out of 5 stars",
                "link": "https://www.amazon.in/dp/B0CX17C3D3",
                "source": "Amazon (Simulated)"
            },
            {
                "title": "Realme Narzo 70 Pro 5G (Glass Green, 8GB RAM, 128GB Storage)",
                "price": "18,999",
                "rating": "4.2 out of 5 stars",
                "link": "https://www.amazon.in/dp/B0CXDPB19C",
                "source": "Amazon (Simulated)"
            },
            {
                "title": "Samsung Galaxy M35 5G (Daybreak Blue, 6GB RAM, 128GB Storage)",
                "price": "19,999",
                "rating": "4.0 out of 5 stars",
                "link": "https://www.amazon.in/dp/B0D7MXJ7X8",
                "source": "Amazon (Simulated)"
            }
        ]
    elif "laptop" in query_lower or "pc" in query_lower or "computer" in query_lower:
        return [
            {
                "title": "HP Laptop 15s, AMD Ryzen 3 5300U, 15.6-inch, 8GB DDR4, 512GB SSD",
                "price": "31,990",
                "rating": "4.0 out of 5 stars",
                "link": "https://www.amazon.in/dp/B09R8B6P6R",
                "source": "Amazon (Simulated)"
            },
            {
                "title": "Lenovo IdeaPad Slim 3 Intel Core i3 12th Gen (15.6 inch, 8GB RAM, 512GB SSD)",
                "price": "34,990",
                "rating": "4.1 out of 5 stars",
                "link": "https://www.amazon.in/dp/B0C3MB8GQL",
                "source": "Amazon (Simulated)"
            },
            {
                "title": "ASUS Vivobook 15, Intel Celeron N4020, 15.6-inch, 8GB RAM, 512GB SSD",
                "price": "23,990",
                "rating": "3.9 out of 5 stars",
                "link": "https://www.amazon.in/dp/B09V7FLVPT",
                "source": "Amazon (Simulated)"
            },
            {
                "title": "Acer Aspire Lite AMD Ryzen 5 5500U Hexa-Core Laptop (8GB RAM, 512GB SSD)",
                "price": "36,990",
                "rating": "4.0 out of 5 stars",
                "link": "https://www.amazon.in/dp/B0C8JZ7HTK",
                "source": "Amazon (Simulated)"
            }
        ]
    elif "headphone" in query_lower or "earphone" in query_lower or "buds" in query_lower:
        return [
            {
                "title": "boAt Airdopes 141 Bluetooth Truly Wireless Earheads",
                "price": "1,299",
                "rating": "3.9 out of 5 stars",
                "link": "https://www.amazon.in/dp/B09N3ZLB3T",
                "source": "Amazon (Simulated)"
            },
            {
                "title": "OnePlus Buds 3 Truly Wireless Bluetooth In Ear Earbuds",
                "price": "5,499",
                "rating": "4.4 out of 5 stars",
                "link": "https://www.amazon.in/dp/B0CQYFCP99",
                "source": "Amazon (Simulated)"
            },
            {
                "title": "Sony WH-CH520 Wireless On-Ear Headphones with Mic",
                "price": "4,490",
                "rating": "4.2 out of 5 stars",
                "link": "https://www.amazon.in/dp/B0BYMC41T2",
                "source": "Amazon (Simulated)"
            },
            {
                "title": "JBL Tune 235NC In Ear Wireless ANC Earbuds with Mic",
                "price": "4,299",
                "rating": "4.0 out of 5 stars",
                "link": "https://www.amazon.in/dp/B0C3R8C5Q1",
                "source": "Amazon (Simulated)"
            }
        ]
    else:
        # Generic products if query is not categorized
        return [
            {
                "title": f"Top Rated {query} Model A - Standard Edition",
                "price": "2,499",
                "rating": "4.5 out of 5 stars",
                "link": "https://www.amazon.in",
                "source": "Amazon (Simulated)"
            },
            {
                "title": f"Premium {query} Model B - Pro Version",
                "price": "8,999",
                "rating": "4.2 out of 5 stars",
                "link": "https://www.amazon.in",
                "source": "Amazon (Simulated)"
            },
            {
                "title": f"Budget {query} Model C - Essential Pack",
                "price": "999",
                "rating": "4.0 out of 5 stars",
                "link": "https://www.amazon.in",
                "source": "Amazon (Simulated)"
            }
        ]

# Custom Crawler that adds realistic browser headers to prevent basic blocks/CAPTCHAs
from scraperai.crawlers.base import BaseCrawler

class CustomRequestsCrawler(BaseCrawler):
    def __init__(self):
        self.current_url = None
        self._page_source = None

    def get(self, url: str):
        self.current_url = url
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Referer": "https://www.google.com/",
            "Connection": "keep-alive"
        }
        res = requests.get(url, headers=headers, timeout=10)
        self._page_source = res.text

    @property
    def page_source(self) -> str:
        return self._page_source

    def click(self, xpath: str) -> None:
        raise NotImplementedError()

    def get_screenshot_as_base64(self) -> str:
        raise NotImplementedError()

    def switch_page(self, pagination: Pagination) -> bool:
        return False


# Scraper logic
def perform_live_scrape(search_query: str) -> List[Dict[str, Any]]:
    # Formulate Amazon search url
    encoded = urllib.parse.quote_plus(search_query)
    start_url = f"https://www.amazon.in/s?k={encoded}"
    
    # Define fields
    fields = WebpageFields(
        static_fields=[
            StaticField(
                field_name="title",
                field_xpath=".//h2//span/text()"
            ),
            StaticField(
                field_name="price",
                field_xpath=".//span[@class='a-price-whole']/text()"
            ),
            StaticField(
                field_name="rating",
                field_xpath=".//span[contains(@class, 'a-icon-alt')]/text()"
            ),
            StaticField(
                field_name="link",
                field_xpath=".//h2/a/@href"
            )
        ],
        dynamic_fields=[]
    )
    
    catalog_item = CatalogItem(
        card_xpath='//div[@data-component-type="s-search-result"]',
        url_xpath='.//h2/a/@href',
        html_snippet='',
        urls_on_page=[]
    )
    
    config = ScraperConfig(
        start_url=start_url,
        page_type=WebpageType.CATALOG,
        pagination=Pagination(type='scroll'),
        catalog_item=catalog_item,
        open_nested_pages=False,
        fields=fields,
        max_pages=1,
        max_rows=10
    )
    
    crawler = None
    try:
        try:
            logger.info("Attempting live scrape with Selenium...")
            crawler = SeleniumCrawler()
            scraper = Scraper(config=config, crawler=crawler)
            scraped_raw = list(scraper.scrape())
            source_type = "Amazon (Live Scrape)"
        except Exception as sel_err:
            logger.warning(f"Selenium setup failed ({str(sel_err)}). Retrying with RequestsCrawler...")
            crawler = CustomRequestsCrawler()
            scraper = Scraper(config=config, crawler=crawler)
            scraped_raw = list(scraper.scrape())
            source_type = "Amazon (HTTP Scrape)"
        
        # Clean results
        results = []
        for item in scraped_raw:
            title = item.get("title", "")
            price = item.get("price", "")
            
            # Clean array structures if lxml returned lists
            if isinstance(title, list) and len(title) > 0:
                title = title[0]
            if isinstance(price, list) and len(price) > 0:
                price = price[0]
                
            rating = item.get("rating", "")
            if isinstance(rating, list) and len(rating) > 0:
                rating = rating[0]
            
            link = item.get("link", "")
            if isinstance(link, list) and len(link) > 0:
                link = link[0]
            
            if title and price:
                full_link = link if link.startswith("http") else f"https://www.amazon.in{link}"
                results.append({
                    "title": str(title).strip(),
                    "price": str(price).strip(),
                    "rating": str(rating).strip() if rating else "N/A",
                    "link": full_link,
                    "source": source_type
                })
        return results
    except Exception as e:
        logger.error(f"Live scrape failed/blocked: {str(e)}")
        # Raise exception to fall back
        raise e
    finally:
        if crawler:
            try:
                crawler.driver.quit()
            except Exception:
                pass

# API endpoint for Conversational Chat
@app.get("/api/chat")
async def chat_endpoint(message: str = Query(..., description="The user chat message")):
    if not message or len(message.strip()) == 0:
        raise HTTPException(status_code=400, detail="Message string must not be empty.")
        
    ai_client, model = get_ai_client()
    
    if not ai_client:
        return {
            "response": "### ⚠️ Configuration Required\n\nAI is not configured. Please add your **OpenRouter API Key** or set up **Ollama** in your `.env` file, and ensure your local model is running.",
            "is_shopping": False,
            "products": [],
            "source": None,
            "query": None
        }
        
    try:
        # 1. Classify Intent (Is it a shopping query?)
        classify_prompt = (
            "You are a shopping intent classifier. Read the user's message and determine if they want to search for, compare, buy, or get recommendations for shopping products/items.\n"
            "Answer with exactly 'YES' or 'NO'. Do not write any other explanation or punctuation.\n\n"
            f"User Message: {message}"
        )
        
        classify_res = ai_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": classify_prompt}],
            temperature=0.0
        )
        classification = classify_res.choices[0].message.content.strip().upper()
        logger.info(f"Classified intent for '{message}': {classification}")
        
        is_shopping = "YES" in classification
        
        if is_shopping:
            # 2. Extract search term
            extract_prompt = (
                "Extract a short, clean shopping search query (keywords only, e.g., 'gaming laptop' or 'smartphone under 20000') "
                "suitable for an e-commerce search engine from the user's message.\n"
                "Return ONLY the extracted query text. Do not add quotes, explanation, or tags.\n\n"
                f"User Message: {message}"
            )
            extract_res = ai_client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": extract_prompt}],
                temperature=0.0
            )
            search_query = extract_res.choices[0].message.content.strip()
            logger.info(f"Extracted search query: {search_query}")
            
            # 3. Perform live scrape
            scraped_products = []
            scraped_source = "Live Scrape"
            try:
                scraped_products = perform_live_scrape(search_query)
                if not scraped_products:
                    scraped_products = get_mock_products(search_query)
                    scraped_source = "Simulated Search (No Live Results)"
            except Exception as scrape_err:
                logger.error(f"Live scrape failed: {scrape_err}")
                scraped_products = get_mock_products(search_query)
                scraped_source = "Simulated Search (Scraper Error)"
                
            # 4. Generate comparative response using live scraped product data
            products_json = json.dumps(scraped_products, indent=2)
            system_instruction = (
                "You are ShopGPT, a premium AI Shopping Assistant. Your goal is to guide the user in their shopping quest.\n"
                "We searched e-commerce platforms and extracted the following real-time products for them:\n"
                f"```json\n{products_json}\n```\n\n"
                "Analyze these items, compare their values/specifications, and list them for the user. "
                "CRITICAL: You MUST include their direct hyperlinks (e.g. [Product Title](URL)) so the user can easily click and view them. "
                "Format your recommendations in clean, easy-to-read Markdown with comparison tables and bullet points. "
                "Be conversational and helpful!"
            )
            
            chat_res = ai_client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": message}
                ]
            )
            ai_response = chat_res.choices[0].message.content
            return {
                "response": ai_response,
                "is_shopping": True,
                "products": scraped_products,
                "source": scraped_source,
                "query": search_query
            }
            
        else:
            # General conversation
            chat_res = ai_client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "You are ShopGPT, a friendly, direct, and intelligent chatbot assistant. Respond naturally to the user's message."},
                    {"role": "user", "content": message}
                ]
            )
            ai_response = chat_res.choices[0].message.content
            return {
                "response": ai_response,
                "is_shopping": False,
                "products": [],
                "source": None,
                "query": None
            }
            
    except Exception as e:
        logger.error(f"Chat processing failed: {str(e)}")
        # Fallback to direct model response on system failure
        try:
            chat_res = ai_client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "You are a helpful AI assistant."},
                    {"role": "user", "content": message}
                ]
            )
            return {
                "response": chat_res.choices[0].message.content,
                "is_shopping": False,
                "products": [],
                "source": None,
                "query": None
            }
        except Exception:
            raise HTTPException(status_code=500, detail=f"LLM Connection failed: {str(e)}")

# Mount static files folder
app.mount("/static", StaticFiles(directory="static"), name="static")

# Route to serve the frontend homepage
@app.get("/")
async def read_index():
    return FileResponse("static/index.html")

if __name__ == "__main__":
    import uvicorn
    # Automatically run on port 8000 when executed directly
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
