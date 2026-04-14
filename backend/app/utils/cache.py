import json
import redis.asyncio as redis
from functools import wraps
from typing import Any, Callable

from app.config import settings

# Инициализируем пул подключений
redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)

def cache_response(ttl_seconds: int = 86400):
    """
    Декоратор для кэширования асинхронных функций в Redis.
    Ключ кэша строится из названия функции и аргументов.
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Пропускаем "self" при составлении ключа
            key_args = [str(arg) for arg in args[1:]] if args and hasattr(args[0], '__dict__') else [str(arg) for arg in args]
            key_kwargs = [f"{k}={v}" for k, v in kwargs.items()]
            cache_key = f"cache:{func.__name__}:{'-'.join(key_args + key_kwargs)}"
            
            try:
                cached_data = await redis_client.get(cache_key)
                if cached_data:
                    return json.loads(cached_data)
            except Exception as e:
                print(f"Redis get error: {e}")
                
            result = await func(*args, **kwargs)
            
            # Кэшируем только непустые результаты
            if result:
                try:
                    await redis_client.setex(cache_key, ttl_seconds, json.dumps(result))
                except Exception as e:
                    print(f"Redis set error: {e}")
                    
            return result
        return wrapper
    return decorator
