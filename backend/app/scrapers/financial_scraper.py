from .base_scraper import BaseScraper

class FinancialScraper(BaseScraper):
    async def scrape(self, query: str):
        return {"source": "Financials", "data": {}}

    async def search(self, inn: str = None) -> dict:
        # Placeholder for searching financial records by INN
        return {}
