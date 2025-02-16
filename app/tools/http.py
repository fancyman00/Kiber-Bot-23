import asyncio
import aiohttp
from loguru import logger
from aiolimiter import AsyncLimiter

async def make_request(
    url: str, method: str, session_settings: dict = {}, **kwargs
) -> tuple:
    async with aiohttp.ClientSession(**session_settings) as session:
        async with session.request(method, url, **kwargs) as response:
            try:
                response.raise_for_status()
                response_json = await response.json()
                if response.status not in [200, 201]:
                    logger.error(
                        f"Ошибка HTTP: {response.status}, сообщение: {response_json}"
                    )
                    response.raise_for_status()  # This will still raise the exception
                return response, response_json
            except aiohttp.ContentTypeError as e:
                logger.exception(f"ContentTypeError: {e}")
                raise  # Re-raise the exception
            except aiohttp.ClientError as e:
                logger.exception(f"ClientError: {e}")
                raise 
            except Exception as e:
                logger.exception(f"Unexpected error: {e}")
                
                raise
RATE_LIMIT = 30
RATE_PERIOD = 60  # в секундах
limiter = AsyncLimiter(max_rate=RATE_LIMIT, time_period=RATE_PERIOD)

async def make_download_request(
    url: str,
    method: str = "GET",
    session_settings: dict = {},
    max_attempts: int = 5,
    **kwargs
) -> tuple:
    """
    Выполняет HTTP-запрос с учётом ограничения скорости и обработки ошибок 429.

    :param url: URL для запроса.
    :param method: Метод запроса (GET, POST и т.д.).
    :param session_settings: Настройки для aiohttp.ClientSession.
    :param max_attempts: Максимальное количество попыток выполнения запроса.
    :param kwargs: Дополнительные параметры для метода session.request.
    :return: Кортеж (response, response_content).
    :raises Exception: Если все попытки завершились неудачно.
    """
    for attempt in range(1, max_attempts + 1):
        async with limiter:
            try:
                async with aiohttp.ClientSession(**session_settings) as session:
                    async with session.request(method, url, **kwargs) as response:
                        if response.status == 429:
                            retry_after = response.headers.get("Retry-After")
                            if retry_after:
                                try:
                                    retry_after = int(retry_after)
                                except ValueError:
                                    retry_after = 5  # Значение по умолчанию, если заголовок некорректен
                            else:
                                retry_after = 5  # Значение по умолчанию, если заголовок отсутствует
                            
                            logger.warning(f"Получен статус 429. Повторная попытка {attempt}/{max_attempts} через {retry_after} секунд.")
                            await asyncio.sleep(retry_after)
                            continue  # Переход к следующей попытке
                        
                        response.raise_for_status()
                        response_content = await response.read()
                        logger.info(f"Успешный запрос. Статус: {response.status}")
                        return response, response_content
            except aiohttp.ClientResponseError as e:
                logger.error(f"HTTP ошибка {e.status}: {e.message}. Попытка {attempt}/{max_attempts}.")
            except aiohttp.ClientError as e:
                logger.error(f"ClientError: {e}. Попытка {attempt}/{max_attempts}.")
            except Exception as e:
                logger.exception(f"Неизвестная ошибка: {e}. Попытка {attempt}/{max_attempts}.")
        
        # Экспоненциальная задержка перед следующей попыткой
        delay = 2 ** attempt
        logger.info(f"Ожидание перед следующей попыткой: {delay} секунд.")
        await asyncio.sleep(delay)
    
    raise Exception(f"Все {max_attempts} попытки выполнения запроса к {url} не удались.")
