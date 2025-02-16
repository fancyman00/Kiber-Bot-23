import asyncio
import subprocess
from io import BytesIO
import os
import tempfile
import time
import uuid

from moviepy import AudioFileClip, CompositeAudioClip, concatenate_audioclips
from moviepy import VideoFileClip
from loguru import logger

from config import BASE_DIR
from tools.elevenlabs import process_text_to_speech


async def test_video():
    data = await process_text_to_speech("Лёша")
    filename = f"{BASE_DIR}/app/assets/video/{uuid.uuid4()}.mp4"
    await overlay_audio(
        f"{BASE_DIR}/app/assets/video/main.mp4",
        f"{BASE_DIR}/app/assets/audio/audio.mp3",
        data,
        filename,
    )


async def overlay_audio(
    video_path: str, audio_path: str, name: BytesIO, file_name: str
) -> None:
    logger.info("Создание видео.")
    start_time = time.perf_counter()
    try:
        await asyncio.to_thread(
            process_audio_video_ffmpeg, video_path, audio_path, name, file_name
        )
    except Exception as e:
        logger.exception(f"Ошибка при наложении аудио: {e}")
        return
    end_time = time.perf_counter()
    elapsed_time = end_time - start_time
    logger.info(f"Время выполнения overlay_audio: {elapsed_time:.6f} секунд")


def process_audio_video(
    video_path: str, audio_path: str, name: BytesIO, file_name: str
) -> None:
    insert_temp = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as insert_temp:
            insert_temp.write(name.getvalue())
            insert_temp.flush()  # Убедитесь, что данные записаны

        # Используем контекстные менеджеры для MoviePy
        with VideoFileClip(video_path) as video_clip, AudioFileClip(
            insert_temp.name
        ) as replacement_audio, AudioFileClip(audio_path) as audio_clip:

            new_audio = concatenate_audioclips(
                [
                    audio_clip.subclipped(0, 29),
                    replacement_audio,
                    audio_clip.subclipped(30),
                ]
            )

            composite_audio = CompositeAudioClip([video_clip.audio, new_audio])
            video_clip.audio = composite_audio

            video_clip.write_videofile(file_name, audio_codec="aac", logger=None)

    except FileNotFoundError:
        logger.exception(f"Файл не найден.")
        return
    except Exception as e:
        logger.exception(f"Ошибка при наложении аудио: {e}")
        return
    finally:
        if insert_temp and os.path.exists(insert_temp.name):
            try:
                os.remove(insert_temp.name)
                logger.info(f"Временный файл {insert_temp.name} удален.")
            except Exception as e:
                logger.error(
                    f"Ошибка при удалении временного файла {insert_temp.name}: {e}"
                )


def process_audio_video_ffmpeg(
    video_path: str, audio_path: str, name: BytesIO, file_name: str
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

        # Комбинируем аудио с видео, сохраняя оригинальный звук
        # Мы используем фильтр amix для смешивания оригинального аудио и нового аудио
        # 1. Оригинальный видео аудио - первый вход [0:a]
        # 2. Новое аудио (combined_audio) - второй вход [1:a]
        # Результат - [aout]
        cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "quiet",
            "-i",
            video_path,  # Входное видео с оригинальным аудио
            "-i",
            combined_audio,  # Новая аудио дорожка
            "-filter_complex",
            "[0:a][1:a]amix=inputs=2:duration=longest:dropout_transition=3[aout]",
            "-map",
            "0:v:0",  # Сопоставляем видео поток из первого входа
            "-map",
            "[aout]",  # Сопоставляем смешанное аудио
            "-c:v",
            "copy",  # Копируем видео поток без изменений
            "-c:a",
            "aac",  # Кодируем аудио в AAC
            "-shortest",  # Обрезаем до длины самого короткого потока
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


if __name__ == "__main__":
    asyncio.run(test_video())
