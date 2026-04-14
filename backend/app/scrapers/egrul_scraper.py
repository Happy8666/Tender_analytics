import aiohttp
from app.config import settings
from app.utils.cache import cache_response

class EgrulScraper:
    """Поиск данных о компании через ДаДата API (ЕГРЮЛ)"""

    def __init__(self):
        self.api_key = settings.DADATA_API_KEY
        self.secret = settings.DADATA_SECRET
        self.base_url = "https://suggestions.dadata.ru/suggestions/api/4_1/rs"

    @cache_response(ttl_seconds=86400)
    async def search(
        self,
        name: str = None,
        inn: str = None,
        ogrn: str = None
    ) -> dict | None:
        """Поиск компании в ЕГРЮЛ"""
        query = inn or ogrn or name
        if not query:
            return None

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/findById/party",
                    json={"query": query, "count": 5},
                    headers={
                        "Authorization": f"Token {self.api_key}",
                        "Content-Type": "application/json",
                    }
                ) as resp:
                    data = await resp.json()

                    if not data.get("suggestions"):
                        # Попробуем через поиск по названию
                        if name:
                            async with session.post(
                                f"{self.base_url}/suggest/party",
                                json={"query": name, "count": 10},
                                headers={
                                    "Authorization": f"Token {self.api_key}",
                                    "Content-Type": "application/json",
                                }
                            ) as resp2:
                                data = await resp2.json()

                    if data.get("suggestions"):
                        suggestion = data["suggestions"][0]
                        d = suggestion.get("data") or {}

                        address_data = d.get("address") or {}
                        management_data = d.get("management") or {}
                        state_data = d.get("state") or {}
                        capital_data = d.get("capital") or {}
                        opf_data = d.get("opf") or {}

                        return {
                            "name": suggestion.get("value"),
                            "inn": d.get("inn"),
                            "ogrn": d.get("ogrn"),
                            "kpp": d.get("kpp"),
                            "legal_address": address_data.get("value"),
                            "director_name": management_data.get("name"),
                            "director_post": management_data.get("post"),
                            "okved_main": d.get("okved"),
                            "okved_type": d.get("okved_type"),
                            "status": state_data.get("status"),
                            "registration_date": state_data.get("registration_date"),
                            "liquidation_date": state_data.get("liquidation_date"),
                            "authorized_capital": capital_data.get("value"),
                            "employees_count": d.get("employee_count"),
                            "type": d.get("type"),  # LEGAL / INDIVIDUAL
                            "branch_type": d.get("branch_type"),
                            "opf": d.get("opf", {}).get("short"),
                            "founders": d.get("founders", []),
                            "phones": [p.get("value") for p in d.get("phones", [])] if d.get("phones") else [],
                            "emails": [e.get("value") for e in d.get("emails", [])] if d.get("emails") else [],
                            "website": d.get("site"),
                            "source": "dadata_egrul"
                        }
                    return None

        except Exception as e:
            print(f"EGRUL search error: {e}")
            return None


# backend/app/scrapers/tender_scraper.py
class TenderScraper:
    """Поиск тендерной истории"""

    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        }

    @cache_response(ttl_seconds=86400)
    async def search(self, inn: str = None) -> list[dict]:
        """Поиск тендеров по ИНН"""
        if not inn:
            return []
        results = []
        try:
            results.extend(await self._search_zakupki(inn))
        except Exception as e:
            print(f"Zakupki search error: {e}")
        return results

    @cache_response(ttl_seconds=86400)
    async def search_by_product(
        self,
        product: str,
        region: str = None
    ) -> list[dict]:
        """Поиск поставщиков по продукту (заглушка)"""
        return []

    async def _search_zakupki(self, inn: str) -> list[dict]:
        """Поиск на zakupki.gov.ru через HTTP парсинг"""
        import aiohttp
        from bs4 import BeautifulSoup
        
        # Эндпоинт поиска по поставщику (ИНН)
        url = f"https://zakupki.gov.ru/epz/order/extendedsearch/results.html?searchString={inn}"
        try:
            async with aiohttp.ClientSession(headers=self.headers) as session:
                async with session.get(url, timeout=12) as resp:
                    if resp.status != 200:
                        return []
                    html = await resp.text()
                    soup = BeautifulSoup(html, "html.parser")
                    
                    tenders = []
                    # Парсим реестровые записи (каждый тендер)
                    for block in soup.find_all("div", {"class": "search-registry-entry-block"}):
                        title_elem = block.find("div", {"class": "registry-entry__body-value"})
                        price_elem = block.find("div", {"class": "price-block__value"})
                        
                        title = title_elem.text.strip() if title_elem else "Неизвестный тендер"
                        price = price_elem.text.strip() if price_elem else "Неизвестна"
                        
                        tenders.append({
                            "title": title,
                            "price": price,
                            "inn": inn,
                            "source": "zakupki.gov.ru"
                        })
                    return tenders[:5] # Отдаем последние 5 тендеров
        except Exception as e:
            print(f"Zakupki scrape exception: {e}")
            return []


# backend/app/scrapers/court_scraper.py
class CourtScraper:
    """Поиск судебных дел (kad.arbitr.ru)"""

    @cache_response(ttl_seconds=86400)
    async def search(self, inn: str = None, name: str = None) -> list[dict]:
        """Поиск судебных дел по ИНН или названию"""
        results = []

        # Поиск на kad.arbitr.ru
        try:
            results.extend(await self._search_kad_arbitr(inn or name))
        except Exception:
            pass

        return results

    async def _search_kad_arbitr(self, query: str) -> list[dict]:
        """Поиск в картотеке арбитражных дел"""
        # Реализация через API или парсинг
        return []


import asyncio
from bs4 import BeautifulSoup

# backend/app/scrapers/financial_scraper.py
class FinancialScraper:
    """Финансовые данные компании"""

    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8"
        }

    @cache_response(ttl_seconds=86400)
    async def search(self, inn: str) -> dict | None:
        """Получение финансовой отчётности"""
        if not inn:
            return None
            
        data = await self._scrape_rusprofile(inn)
        if not data:
            data = await self._scrape_zachestnyibiznes(inn)
            
        return data

    async def _scrape_rusprofile(self, inn: str) -> dict | None:
        """Парсинг rusprofile.ru. Best-effort из-за капч."""
        import aiohttp
        url = f"https://www.rusprofile.ru/search?query={inn}"
        try:
            async with aiohttp.ClientSession(headers=self.headers) as session:
                async with session.get(url, timeout=10) as resp:
                    if resp.status != 200:
                        return None
                    html = await resp.text()
                    soup = BeautifulSoup(html, "html.parser")
                    
                    revenue_elem = soup.find("div", {"class": "finance-info-value"})
                    reliability = soup.find("div", {"class": "rely-score-badge"})
                    
                    if not revenue_elem and not reliability:
                        return None
                        
                    return {
                        "revenue_raw": revenue_elem.text.strip() if revenue_elem else None,
                        "reliability_raw": reliability.text.strip() if reliability else None,
                        "source": "rusprofile_scraper"
                    }
        except Exception as e:
            print(f"Rusprofile scrape error for {inn}: {e}")
            return None

    async def _scrape_zachestnyibiznes(self, inn: str) -> dict | None:
        """Резервный парсинг zachestnyibiznes.ru"""
        import aiohttp
        url = f"https://zachestnyibiznes.ru/search?query={inn}"
        try:
            async with aiohttp.ClientSession(headers=self.headers) as session:
                async with session.get(url, timeout=10) as resp:
                    if resp.status != 200:
                        return None
                    return {
                        "found_in_zachestnyibiznes": True,
                        "source": "zachestnyibiznes_scraper"
                    }
        except Exception:
            return None


# backend/app/scrapers/review_scraper.py
class ReviewScraper:
    """Поиск отзывов о компании"""

    @cache_response(ttl_seconds=86400)
    async def search(self, name: str) -> list[dict]:
        """Поиск отзывов на различных площадках"""
        # Поиск на отзовиках, 2GIS, Яндекс.Карты и т.д.
        return []