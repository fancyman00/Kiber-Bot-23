from redis import Redis
from config import settings

import pandas as pd

def setup(file_path):
    redis_chats = Redis(
        host=settings.REDIS.HOST,
        port=settings.REDIS.PORT,
        username=settings.REDIS.USER,
        password=settings.REDIS.PASS,
        db=5,
    )
    # Чтение Excel файла
    df = pd.read_excel(file_path, header=None)
    
    # Итерируемся по всем строкам DataFrame
    for index, row in df.iterrows():        
        # Добавляем в результат
        redis_chats.set(str(row[0]).lower(), str(row[1]))

def get_all_values():
    redis_chats = Redis(
        host=settings.REDIS.HOST,
        port=settings.REDIS.PORT,
        username=settings.REDIS.USER,
        password=settings.REDIS.PASS,
        db=5,
    )

    cursor = 0
    all_values = {}

    while True:
        cursor, keys = redis_chats.scan(cursor)

        for key in keys:
            all_values[key.decode('utf-8')] = redis_chats.get(key).decode('utf-8')  # Assuming the value is a string

        if cursor == 0:
            break

    return list(all_values.values())