import sys

path = 'backend/app/services/search_orchestrator.py'
content = open(path, encoding='utf-8').read()

# Find the prompt block and replace it
start_marker = '        prompt = f"""Ты — старший B2B sourcing специалист. Составь подробный отчёт в формате Markdown.'
end_marker = '"""\n\n        response = await llm_service.chat('

start_idx = content.find(start_marker)
end_idx = content.find(end_marker)

if start_idx == -1 or end_idx == -1:
    print(f"Markers not found! start={start_idx}, end={end_idx}")
    sys.exit(1)

new_prompt = '''        prompt = f"""Ты — старший B2B sourcing специалист. Составь подробный отчёт в формате Markdown.

Запрос: "{query}"

Данные о компаниях (JSON):
{companies_json}

---

## 📊 Сводная таблица поставщиков

Добавь каждую компанию из данных отдельной строкой:

| # | Компания | Страна | Сайт | Тип | Своё производство | Экспорт | Доверие |
|---|----------|--------|------|-----|-------------------|---------|---------|

---

## 🏆 Контактная книга

Для КАЖДОЙ компании из данных сделай карточку:

### [номер]. 🏭 [Название компании]
**Тип:** [категория] | **Страна:** [страна]

| Поле | Данные |
|------|--------|
| 🌐 Сайт | [сайт или —] |
| 📍 Адрес | [адреса или —] |
| 📞 Телефоны | [номера с ролями или —] |
| 📧 Email | [email или —] |
| 👤 Контакт | [имя и роль или —] |

**Автопроверка:** [что из данных подтверждает специализацию]
**Доверие:** [уровень и обоснование]

---

ПРАВИЛА:
- Не выдумывай контакты — только из данных
- Пустые поля ставь как —
- Таблица должна быть валидным Markdown (с разделительной строкой |---|)
- Никаких блоков RFQ, писем, вопросов и "требует проверки"
"""'''

result = content[:start_idx] + new_prompt + '\n\n        response = await llm_service.chat(' + content[end_idx + len(end_marker):]
open(path, 'w', encoding='utf-8').write(result)
print(f"OK: replaced prompt block (was at {start_idx}-{end_idx})")
