from .base_scraper import BaseScraper

class TenderScraper(BaseScraper):
    async def scrape(self, query: str):
        return {"source": "Tenders", "data": {}}

    async def search(self, inn: str = None) -> list:
        # Placeholder for searching tender history by INN
        return []

    async def search_by_product(self, product: str, region: str = None) -> list:
        # Placeholder for searching companies by product in tenders
        return []
