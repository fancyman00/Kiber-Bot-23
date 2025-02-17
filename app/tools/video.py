import asyncio
import subprocess
from io import BytesIO
import os
import tempfile
import time
import uuid

from loguru import logger

from tools.video_test import overlay_text_on_video
from config import BASE_DIR

async def overlay_audio(
    video_path: str, audio_path: str, name: BytesIO, file_name: str, name_text: str
) -> None:
    logger.info("Создание видео.")
    start_time = time.perf_counter()
    try:
        await asyncio.to_thread(
            process_audio_video_ffmpeg, video_path, audio_path, name, file_name, name_text
        )
        logger.info(f"{os.path.getsize(file_name) / (1024 * 1024)}")
    except Exception as e:
        logger.exception(f"Ошибка при наложении аудио: {e}")
        return
    end_time = time.perf_counter()
    elapsed_time = end_time - start_time
    logger.info(f"Время выполнения overlay_audio: {elapsed_time:.6f} секунд")

import subprocess
import tempfile
import os
from io import BytesIO

def process_audio_video_ffmpeg(
    video_path: str, audio_path: str, name: BytesIO, file_name: str, name_text: str
) -> None:
    insert_temp = None
    temp_audio1 = None
    temp_audio2 = None
    combined_audio = None  # Инициализируем переменную
    try:
        # Создаём временный файл для заменяющего аудио
        with tempfile.NamedTemporaryFile(
            suffix=".mp3", delete=False
        ) as insert_temp_file:
            insert_temp_file.write(name.getvalue())
            insert_temp_file.flush()
            insert_temp = insert_temp_file.name  # Сохраняем путь

        # Создаём временные файлы для частей аудио
        with tempfile.NamedTemporaryFile(
            suffix=".mp3", delete=False
        ) as temp_audio1_file, tempfile.NamedTemporaryFile(
            suffix=".mp3", delete=False
        ) as temp_audio2_file:
            temp_audio1 = temp_audio1_file.name
            temp_audio2 = temp_audio2_file.name

            # Вырезаем первые 29 секунд
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-loglevel",
                    "quiet",
                    "-i",
                    audio_path,
                    "-t",
                    "29",
                    "-c",
                    "copy",
                    temp_audio1,
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            # Вырезаем аудио после 30 секунд
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-loglevel",
                    "quiet",
                    "-i",
                    audio_path,
                    "-ss",
                    "30",
                    "-c",
                    "copy",
                    temp_audio2,
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        # Объединяем аудио части
        with tempfile.NamedTemporaryFile(
            suffix=".mp3", delete=False
        ) as combined_audio_file:
            combined_audio = combined_audio_file.name
            # Создаём файл списка для ffmpeg
            concat_list_path = combined_audio + "_list.txt"
            with open(concat_list_path, "w") as f:
                f.write(f"file '{temp_audio1}'\n")
                f.write(f"file '{insert_temp}'\n")
                f.write(f"file '{temp_audio2}'\n")

            # Объединяем аудио части с помощью ffmpeg concat
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-loglevel",
                    "quiet",
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    concat_list_path,
                    "-c",
                    "copy",
                    combined_audio,
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            os.remove(concat_list_path)  # Удаляем временный список файлов

        # Комбинируем аудио с видео, добавляем текст
        cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "quiet",
            "-i",
            video_path,
            "-i",
            combined_audio,
            "-filter_complex",
            f"[0:v]drawtext=text='{str(name_text).capitalize()}':enable='between(t\\,11\\,11.76)':x=(w-text_w)/2:y=(h-text_h)/2:fontcolor=black:fontsize=40[vout];[0:a][1:a]amix=inputs=2:duration=longest:dropout_transition=3[aout]",
            "-map",
            "[vout]",
            "-map",
            "[aout]",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-shortest",
            file_name,
        ]
        subprocess.run(
            cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )

    except subprocess.CalledProcessError as e:
        logger.exception(f"Ошибка при обработке с помощью ffmpeg: {e}")
        return
    except FileNotFoundError:
        logger.exception("Файл не найден.")
        return
    except Exception as e:
        logger.exception(f"Неизвестная ошибка: {e}")
        return
    finally:
        # Удаление временных файлов
        for temp_file in [insert_temp, temp_audio1, temp_audio2, combined_audio]:
            if temp_file and os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                    logger.info(f"Временный файл {temp_file} удален.")
                except Exception as e:
                    logger.error(
                        f"Ошибка при удалении временного файла {temp_file}: {e}"
                    )

