from .base_scraper import BaseScraper

class CourtScraper(BaseScraper):
    async def scrape(self, query: str):
        return {"source": "Courts", "data": {}}

    async def search(self, inn: str = None) -> list:
        # Placeholder for searching court records by INN
        return []
