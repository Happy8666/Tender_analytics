from .base_scraper import BaseScraper

class ReviewScraper(BaseScraper):
    async def scrape(self, query: str):
        return {"source": "Reviews", "data": {}}

    async def search(self, name: str = None) -> list:
        # Placeholder for searching reviews by company name
        return []
