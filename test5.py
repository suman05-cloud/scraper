from scraperai import Scraper, RequestsCrawler
from scraperai.models import ScraperConfig, WebpageFields, StaticField, WebpageType, CatalogItem, Pagination


# 1. Define the fields to extract from each item/card on the catalog page
# In catalog mode, fields are evaluated RELATIVE to the item's card_xpath, so we use relative XPaths (starting with .)
fields = WebpageFields(
    static_fields=[
        StaticField(
            field_name="title",
            field_xpath=".//h3/a/@title"
        ),
        StaticField(
            field_name="price",
            field_xpath=".//p[@class='price_color']/text()"
        ),
        StaticField(
            field_name="link",
            field_xpath=".//h3/a/@href"
        )
    ],
    dynamic_fields=[]
)

# 2. Define the CatalogItem details (how to find product cards on the catalog page)
catalog_item = CatalogItem(
    card_xpath='//article[@class="product_pod"]',
    url_xpath='//article[@class="product_pod"]/h3/a/@href',
    html_snippet='',  # Empty string is fine for manual execution
    urls_on_page=[]   # Empty list is fine for manual execution
)

# 3. Create the scraper configuration for a catalog listing page
config = ScraperConfig(
    start_url="https://books.toscrape.com/",
    page_type=WebpageType.CATALOG,
    pagination=Pagination(type='scroll'),  # Using a scroll pagination type (which requests crawler returns False for immediately) to prevent NoneType AttributeError
    catalog_item=catalog_item,     # Used to divide the page into cards
    open_nested_pages=False,      # Scrape fields directly from the card (do not open product details page)
    fields=fields,
    max_pages=1,
    max_rows=10                   # Extract top 10 items
)

# 4. Instantiate the fast RequestsCrawler (HTTP requests only, no browser window, runs instantly)
print("Initializing fast RequestsCrawler (No Browser UI)...")
crawler = RequestsCrawler()

print(f"Scraping catalog page: {config.start_url}")
scraper = Scraper(config=config, crawler=crawler)

# 5. Execute and print results
results = list(scraper.scrape())

print(f"\n--- Successfully Extracted {len(results)} Books ---")
for index, item in enumerate(results, start=1):
    print(f"{index}. Title: {item['title']} | Price: {item['price']} | Link: {item['link']}")
