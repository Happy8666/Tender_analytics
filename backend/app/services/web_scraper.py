# backend/app/services/web_scraper.py
import aiohttp
import asyncio
from typing import Optional
from bs4 import BeautifulSoup

from app.config import settings


class WebSearchService:
    """Сервис умного поиска в интернете"""

    def __init__(self):
        self.tavily_key = settings.TAVILY_API_KEY
        self.serper_key = settings.SERPER_API_KEY

    async def search(
        self,
        query: str,
        num_results: int = 10,
        search_type: str = "general"
    ) -> list[dict]:
        """Поиск через несколько источников"""
        results = []

        # Tavily — AI-powered search (лучшее качество)
        if self.tavily_key:
            tavily_results = await self._search_tavily(query, num_results)
            results.extend(tavily_results)

        # Serper — Google Search API (запасной)
        if self.serper_key and len(results) < num_results:
            serper_results = await self._search_serper(query, num_results)
            results.extend(serper_results)

        # Дедупликация
        seen_urls = set()
        unique_results = []
        for r in results:
            url = r.get("url", "")
            if url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(r)

        return unique_results[:num_results]

    async def _search_tavily(self, query: str, num_results: int) -> list[dict]:
        """Поиск через Tavily API (AI-powered search)"""
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as session:
                async with session.post(
                    "https://api.tavily.com/search",
                    json={
                        "api_key": self.tavily_key,
                        "query": query,
                        "search_depth": "advanced",
                        "include_answer": True,
                        "include_raw_content": True,
                        "max_results": num_results,
                    }
                ) as resp:
                    if resp.status != 200:
                        print(f"Tavily API error: {resp.status}")
                        return []
                    data = await resp.json()
                    results = []
                    for item in data.get("results", []):
                        results.append({
                            "title": item.get("title", ""),
                            "url": item.get("url", ""),
                            "content": item.get("content", ""),
                            "raw_content": item.get("raw_content", ""),
                            "score": item.get("score", 0),
                            "source": "tavily",
                        })
                    # Добавляем AI-ответ
                    if data.get("answer"):
                        results.insert(0, {
                            "title": "AI Summary",
                            "content": data["answer"],
                            "source": "tavily_ai",
                        })
                    return results
        except Exception as e:
            print(f"Tavily error: {e}")
            return []

    async def _search_serper(self, query: str, num_results: int) -> list[dict]:
        """Поиск через Serper (Google)"""
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as session:
                async with session.post(
                    "https://google.serper.dev/search",
                    json={"q": query, "num": num_results, "gl": "ru", "hl": "ru"},
                    headers={"X-API-KEY": self.serper_key}
                ) as resp:
                    if resp.status != 200:
                        print(f"Serper API error: {resp.status}")
                        return []
                    data = await resp.json()
                    results = []
                    for item in data.get("organic", []):
                        results.append({
                            "title": item.get("title", ""),
                            "url": item.get("link", ""),
                            "content": item.get("snippet", ""),
                            "source": "google",
                        })
                    return results
        except Exception as e:
            print(f"Serper error: {e}")
            return []

    async def scrape_page(self, url: str) -> Optional[dict]:
        """Скрейпинг конкретной страницы"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url,
                    timeout=aiohttp.ClientTimeout(total=15),
                    headers={"User-Agent": "Mozilla/5.0"}
                ) as resp:
                    html = await resp.text()
                    soup = BeautifulSoup(html, "html.parser")

                    # Удаляем скрипты и стили
                    for tag in soup(["script", "style", "nav", "footer", "header"]):
                        tag.decompose()

                    text = soup.get_text(separator="\n", strip=True)

                    return {
                        "url": url,
                        "title": soup.title.string if soup.title else "",
                        "text": text[:5000],  # Лимит
                        "meta": {
                            "description": soup.find("meta", {"name": "description"}),
                        }
                    }
        except Exception as e:
            print(f"Scrape error for {url}: {e}")
            return None