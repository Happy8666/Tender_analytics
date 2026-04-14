# backend/app/agents/search_agent.py
import asyncio
from typing import Optional, AsyncGenerator

from app.services.llm_service import llm_service
from app.scrapers.egrul_scraper import EgrulScraper
from app.scrapers.tender_scraper import TenderScraper
from app.scrapers.court_scraper import CourtScraper
from app.scrapers.financial_scraper import FinancialScraper
from app.scrapers.review_scraper import ReviewScraper
from app.services.web_scraper import WebSearchService


class SearchAgent:
    """
    Агент поиска — координирует сбор данных из множества источников
    и формирует единую картину по контрагенту.
    """

    def __init__(self):
        self.web_search = WebSearchService()
        self.egrul = EgrulScraper()
        self.tenders = TenderScraper()
        self.courts = CourtScraper()
        self.finance = FinancialScraper()
        self.reviews = ReviewScraper()

    async def search_by_params(
        self,
        params: dict
    ) -> AsyncGenerator[dict, None]:
        """
        Основной метод поиска контрагентов по параметрам от IntentAgent.
        """
        strategy = params.get("search_strategy", "broad")
        
        if params.get("is_specific") and params.get("company_name"):
            # Поиск конкретной компании
            yield {"type": "progress", "message": "🔍 Ищу конкретную компанию..."}
            
            contractors = await self._search_specific_company(
                name=params["company_name"],
                inn=params.get("inn"),
                progress_callback=None
            )
            yield {"type": "results", "contractors": contractors}

        elif strategy == "targeted":
            # Целевой поиск по отрасли/услуге
            async for event in self._targeted_search(params["search_params"]):
                yield event

        else:
            # Широкий поиск (broad)
            yield {"type": "progress", "message": "🌐 Запускаю расширенный поиск..."}
            
            # Мы используем ту же логику что и в _broad_search но внутри генератора
            prompt = f"""На основе параметров поиска: {params['search_params']}
Предложи 7-10 конкретных B2B поисковых запросов для Google/Yandex.
Цель: найти реальных производителей, OEM, дистрибьюторов.
Формат: JSON массив строк."""

            queries_response = await llm_service.chat(
                messages=[{"role": "user", "content": prompt}],
                system_prompt="Ты эксперт по тендерам и госзакупкам в России. Генерируй 7-10 максимально разнообразных запросов для поиска реальных компаний.",
                temperature=0.4,
            )

            import json
            try:
                queries = json.loads(queries_response.strip().strip("```json").strip("```"))
            except json.JSONDecodeError:
                queries = [params["search_params"].get("product_service", "поставщик")]

            async for event in self._targeted_search({**params["search_params"], "_queries": queries}):
                yield event

    async def _search_specific_company(
        self,
        name: str,
        inn: str = None,
        progress_callback=None
    ) -> list[dict]:
        """Поиск конкретной компании и сбор всех данных"""

        tasks = []

        # 1. Поиск в ЕГРЮЛ / DaData
        if progress_callback:
            await progress_callback("📋 Проверяю ЕГРЮЛ...")
        tasks.append(self.egrul.search(name=name, inn=inn))

        # 2. Поиск в интернете
        if progress_callback:
            await progress_callback("🌐 Ищу в интернете...")
        search_queries = await self._generate_search_queries(name, "verification")
        for query in search_queries:
            tasks.append(self.web_search.search(query))

        # Выполняем параллельно
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Обработка результатов ЕГРЮЛ
        company_data = {}
        if not isinstance(results[0], Exception) and results[0]:
            company_data = results[0]

        # Обработка веб-результатов
        web_results = []
        for r in results[1:]:
            if not isinstance(r, Exception) and r:
                web_results.extend(r if isinstance(r, list) else [r])

        # Дополнительная проверка, если ИНН найден
        inn_found = company_data.get("inn", inn)
        if inn_found:
            if progress_callback:
                await progress_callback("⚖️ Проверяю судебные дела...")
            court_data = await self.courts.search(inn=inn_found)

            if progress_callback:
                await progress_callback("📊 Загружаю финансовые данные...")
            finance_data = await self.finance.search(inn=inn_found)

            if progress_callback:
                await progress_callback("📝 Ищу отзывы...")
            review_data = await self.reviews.search(name=name)

            if progress_callback:
                await progress_callback("🏆 Проверяю тендерную историю...")
            tender_data = await self.tenders.search(inn=inn_found)

            company_data.update({
                "court_cases": court_data,
                "finances": finance_data,
                "reviews": review_data,
                "tender_history": tender_data,
            })
            
        company_data.update({
            "name": company_data.get("name", name), # Возвращаем имя из запроса если не найдено в DaData
            "web_mentions": web_results,
        })

        return [company_data] if company_data.get("name") or company_data.get("web_mentions") else []

    async def _targeted_search(
        self,
        search_params: dict
    ) -> AsyncGenerator[dict, None]:
        """Целевой поиск по параметрам"""

        # Генерируем запросы
        if "_queries" in search_params:
            queries = search_params["_queries"]
        else:
            product = search_params.get("product", search_params.get("product_service", "поставщик"))
            geography = search_params.get("geography") or search_params.get("region") or "Россия"
            prompt = f"Сгенерируй 7-10 поисковых запросов для: {product} в {geography}. Только JSON массив строк."
            response = await llm_service.chat(
                messages=[{"role": "user", "content": prompt}],
                system_prompt="Генерируй JSON массив. Только строки.",
            )
            import json
            try:
                queries = json.loads(response.strip().strip("```json").strip("```"))
            except:
                queries = [f"{product} производитель"]

        all_companies = []

        for i, query in enumerate(queries):
            yield {"type": "progress", "message": f"(Search) Поиск ({i+1}/{len(queries)}): {query[:50]}..."}
            
            print(f"[SEARCH] Requesting Tavily/Serper for query: {query}", flush=True)
            web_results = await self.web_search.search(query, num_results=10)
            print(f"[OK] Found {len(web_results)} web results for query: {query}", flush=True)
            
            all_companies.extend(web_results)

        yield {"type": "progress", "message": "[ANALYSIS] Анализирую найденные компании..."}
        print(f"[ANALYSIS] Total raw results collected: {len(all_companies)}. Starting extraction...", flush=True)
        
        extracted = await self._extract_companies_from_results(all_companies, search_params)
        print(f"[OK] Extracted {len(extracted)} companies.", flush=True)

        if not extracted:
             yield {"type": "progress", "message": "[!] Реальные компании не найдены. Попробуйте другой запрос."}
             yield {"type": "results", "contractors": []}
             return

        # Обогащаем и фильтруем по SYSTEM.md
        enriched = []
        print(f"💎 Starting enrichment for {len(extracted[:15])} companies...", flush=True)
        for i, company in enumerate(extracted[:15]):
            comp_name = company.get('name', 'N/A')
            url = company.get("website", "")
            
            yield {"type": "progress", "message": f"📊 Глубокий анализ: {comp_name} ({i+1}/{len(extracted[:15])})"}
            print(f"📊 Deep analysis ({i+1}/15): {comp_name}...", flush=True)
            
            # Обогащаем (парсим сайт, ищем контакты)
            enriched_data = await self._enrich_company(company)
            
            # Валидация по SYSTEM.md: минимум 2 поля (website, email, phone)
            valid_fields = 0
            if enriched_data.get("website") and enriched_data.get("website") != "—": valid_fields += 1
            
            # Считаем почту (может быть списком или строкой)
            emails = enriched_data.get("emails") or enriched_data.get("email")
            if emails: valid_fields += 1
            
            # Считаем телефоны
            phones = enriched_data.get("phones") or enriched_data.get("phone")
            if phones: valid_fields += 1
            
            if valid_fields < 2:
                print(f"⚠️ Company {comp_name} rejected: only {valid_fields} fields found (min 2 required).", flush=True)
                continue

            # Установка Confidence по SYSTEM.md (HIGH: сайт + контакт. MEDIUM: только сайт)
            has_contact = (emails or phones)
            if enriched_data.get("website") and has_contact:
                enriched_data["confidence"] = "HIGH"
            else:
                enriched_data["confidence"] = "MEDIUM"

            enriched.append(enriched_data)

        yield {"type": "results", "contractors": enriched}


    async def _generate_search_queries(
        self,
        company_name: str,
        search_type: str
    ) -> list[str]:
        """Генерация поисковых запросов через LLM"""
        prompt = f"""Сгенерируй поисковые запросы для {'проверки' if search_type == 'verification' else 'поиска'} компании "{company_name}".

Нужны запросы для поиска:
1. Официальная информация
2. Отзывы клиентов
3. Судебные дела
4. Новости
5. Финансовая информация

Верни JSON массив из 5-8 поисковых запросов на русском языке."""

        response = await llm_service.chat(
            messages=[{"role": "user", "content": prompt}],
            system_prompt="Генерируй точные поисковые запросы для Google/Yandex.",
            temperature=0.3,
        )

        import json
        try:
            return json.loads(response.strip().strip("```json").strip("```"))
        except json.JSONDecodeError:
            return [
                f"{company_name} отзывы",
                f"{company_name} ИНН ОГРН",
                f"{company_name} судебные дела",
                f"{company_name} тендеры госзакупки",
            ]

    async def _extract_companies_from_results(
        self,
        raw_results: list,
        search_params: dict
    ) -> list[dict]:
        """
        Извлекает структурированные данные о компаниях.
        Использует raw_content для глубокого анализа.
        """
        if not raw_results:
            return []

        # Объединяем контент для анализа (приоритизируем raw_content)
        # Берем первые 15-20 самых релевантных ссылок
        context_parts = []
        for r in raw_results[:20]:
            title = r.get("title", "")
            url = r.get("url", "")
            content = r.get("raw_content") or r.get("content", "")
            context_parts.append(f"SOURCE: {url}\nTITLE: {title}\nTEXT:\n{content[:2500]}\n---")

        context_text = "\n".join(context_parts)

        STRICT_EXCLUSIONS = """
СТРОГО ИСКЛЮЧАТЬ:
- Агрегаторы: Alibaba, Ozon, Avito, Tiu.ru, pulscen.ru, Kompass, и аналоги.
- Компании без сайта.
"""

        prompt = f"""Ниже представлен текст из результатов поиска. Извлеки реально существующих B2B поставщиков (производителей/дистрибьюторов).

ТЕКСТ ДЛЯ АНАЛИЗА:
{context_text[:50000]}

ПАРАМЕТРЫ ПОИСКА: {search_params}

{STRICT_EXCLUSIONS}

Для каждого поставщика извлеки:
- name: название
- website: официальный домен (например, littek.ru)
- email: почту (если есть в тексте)
- phone: телефон (если есть)
- company_category: Производитель | Дистрибьютор
- description: краткое описание того, почему это подходит под запрос.

Верни JSON массив объектов.
"""

        response = await llm_service.structured_output(
            prompt=prompt,
            system_prompt="Ты — аналитик данных. Твоя задача — извлекать ТОЛЬКО реальные контакты из текста. Не придумывай данные.",
            schema_description='[{"name": "...", "website": "...", "email": "...", "phone": "...", "company_category": "...", "description": "..."}]'
        )

        if isinstance(response, list):
            return response
        return response.get("suppliers", response.get("companies", []))

    async def _enrich_company(self, company: dict) -> dict:
        """Обогащение данных о компании"""
        inn = company.get("inn")
        name = company.get("name")

        if inn:
            # Данные из ЕГРЮЛ
            try:
                egrul_data = await self.egrul.search(inn=inn)
                if egrul_data:
                    company.update(egrul_data)
            except Exception:
                pass

            # Финансовые данные
            try:
                finance = await self.finance.search(inn=inn)
                company["finances"] = finance
            except Exception:
                pass

        # ВСЕГДА ищем контакты через сеть — для полной разведки
        try:
            web_contacts = await self._search_contacts_online(
                company.get("name") or company.get("inn"),
                company.get("inn")
            )
            if web_contacts:
                # Сайт
                if web_contacts.get("website") and not company.get("website"):
                    company["website"] = web_contacts["website"]

                # Телефоны: простые номера
                existing_phones = set(company.get("phones", []))
                new_phones = [p.get("number") for p in web_contacts.get("phones", []) if p.get("number")]
                company["phones"] = list(existing_phones.union(new_phones))

                # Телефоны: структурированные (с ролями отделов)
                company["phones_detailed"] = web_contacts.get("phones", [])

                # Email
                existing_emails = set(company.get("emails", []))
                new_emails = web_contacts.get("emails", [])
                company["emails"] = list(existing_emails.union(new_emails))

                # Факс
                if web_contacts.get("fax"):
                    company["fax"] = web_contacts["fax"]

                # Адреса филиалов/производств
                if web_contacts.get("addresses"):
                    company["additional_addresses"] = web_contacts["addresses"]

                # Контактное лицо
                if web_contacts.get("contact_person"):
                    company["contact_person"] = web_contacts["contact_person"]
        except Exception as e:
            print(f"Web contact enrichment error: {e}")

        # 🌐 ВОССТАНОВЛЕНИЕ САЙТА: если сайта всё еще нет, ищем его целенаправленно
        if not company.get("website") or company.get("website") == "—":
            try:
                name = company.get("name") or "компания"
                print(f"🔍 Website Recovery for: {name}", flush=True)
                # Ищем официальный сайт по имени и городу/ИНН
                inn_part = f"ИНН {company.get('inn')}" if company.get('inn') else ""
                recovery_query = f"{name} {company.get('city', '')} {inn_part} официальный сайт контакты"
                search_results = await self.web_search.search(recovery_query, num_results=3)
                if search_results:
                    # Просим LLM вытащить именно домен
                    recovery_prompt = f"Из результатов поиска для '{name}' вытащи только ОФИЦИАЛЬНЫЙ САЙТ компании.\n\nРезультаты:\n{json.dumps(search_results, ensure_ascii=False)}\n\nВерни только URL или пустую строку."
                    found_url = await llm_service.chat(
                        messages=[{"role": "user", "content": recovery_prompt}],
                        system_prompt="Ты — эксперт по поиску доменов. Верни только чистую ссылку. Не пиши лишних слов.",
                    )
                    found_url = found_url.strip().strip("<>").split()[0] if found_url.strip() else ""
                    if found_url and ("http" in found_url or "." in found_url):
                        # Проверяем на живость
                        is_alive = await self._verify_url_fast(found_url)
                        if is_alive:
                            company["website"] = found_url
                            print(f"✨ Recovered website: {found_url}", flush=True)
            except Exception as e:
                print(f"Website recovery error for {name}: {e}")

        return company

    async def _verify_url_fast(self, url: str) -> bool:
        """Быстрая проверка URL на доступность"""
        if not url or url == "—": return False
        if not url.startswith("http"): url = "http://" + url
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.head(url, timeout=4, allow_redirects=True) as resp:
                    return resp.status < 400
        except:
            return False

    async def _search_contacts_online(self, name: str, inn: str = None) -> dict:
        """Богатый поиск контактов компании: телефоны с ролями, факс, адреса, контактное лицо"""
        # Два запроса: общий + телефоны
        queries = [
            f"{name} {f'ИНН {inn}' if inn else ''} официальный сайт контакты телефон",
            f"{name} отдел продаж телефон факс контактное лицо",
        ]

        all_results = []
        for q in queries:
            results = await self.web_search.search(q, num_results=5)
            if results:
                all_results.extend(results)

        import json
        if not all_results:
            return {}

        prompt = f"""Из результатов поиска извлеки полную контактную базу компании: {name}

Результаты поиска:
{json.dumps(all_results[:12], ensure_ascii=False)}

Извлеки МАКСИМАЛЬНО полную информацию:

1. Официальный сайт (website)
2. Телефоны: для КАЖДОГО номера укажи роль (Отдел продаж, Генеральный директор, Бухгалтерия, ОТК, Техотдел, Канцелярия и т.д.)
3. Факс (если есть)
4. Email-адреса (все найденные)
5. Адреса: основной + дополнительные (филиалы, цеха, склад)
6. Контактное лицо (Имя Фамилия Отчество, должность)

Верни JSON:
{{
    "website": "",
    "phones": [
        {{"number": "+7...", "role": "Отдел продаж"}},
        {{"number": "+7...", "role": "Генеральный директор"}},
        {{"number": "+7...", "role": "Бухгалтерия"}}
    ],
    "fax": "+7...",
    "emails": [""],
    "addresses": [
        {{"type": "Основной", "address": ""}},
        {{"type": "Производство", "address": ""}}
    ],
    "contact_person": {{"name": "", "role": ""}}
}}
Если данных нет — оставляй пустым полем. Не выдумывай."""

        try:
            contacts = await llm_service.structured_output(
                prompt=prompt,
                system_prompt="""Ты — специалист по разведке контактов B2B-компаний.
Извлекай только реально найденные данные. Неподтверждённые данные не добавляй. Телефоны без роли — не добавляй.""",
                schema_description='{"website": "", "phones": [{"number": "", "role": ""}], "fax": "", "emails": [], "addresses": [{"type": "", "address": ""}], "contact_person": {"name": "", "role": ""}}'
            )
            return contacts
        except Exception:
            return {}


search_agent = SearchAgent()