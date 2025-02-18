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
    modified_audio1 = None
    modified_audio2 = None
    combined_audio = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as insert_temp_file:
            insert_temp_file.write(name.getvalue())
            insert_temp_file.flush()
            insert_temp = insert_temp_file.name
        temp_trimmed = insert_temp + "_trimmed.mp3"

        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "quiet", "-i", insert_temp,
            "-af", "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.1:stop_periods=1:stop_threshold=-50dB:stop_silence=0.1",
            "-t", "1", "-c:a", "libmp3lame", temp_trimmed
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_audio1_file, tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_audio2_file:
            temp_audio1 = temp_audio1_file.name
            temp_audio2 = temp_audio2_file.name

            subprocess.run([
                "ffmpeg", "-y", "-loglevel", "quiet", "-i", audio_path, "-t", "26.5", "-c", "copy", temp_audio1
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            subprocess.run([
                "ffmpeg", "-y", "-loglevel", "quiet", "-i", audio_path, "-ss", "27.5", "-c", "copy", temp_audio2
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as modified_audio1_file, tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as modified_audio2_file, tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as modified_audio3_file:
            modified_audio1 = modified_audio1_file.name
            modified_audio2 = modified_audio2_file.name
            modified_audio3 = modified_audio3_file.name

            for temp_audio, modified_audio in [(temp_audio1, modified_audio1), (temp_audio2, modified_audio2), (insert_temp, modified_audio3)]:
                subprocess.run([
                    "ffmpeg", "-y", "-loglevel", "quiet", "-i", temp_audio, "-af",
                    "asetrate=44100*0.8,atempo=1.25",
                    "-c:a", "libmp3lame", modified_audio
                ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as combined_audio_file:
            combined_audio = combined_audio_file.name
            concat_list_path = combined_audio + "_list.txt"
            with open(concat_list_path, "w") as f:
                f.write(f"file '{modified_audio1}'\n")
                f.write(f"file '{modified_audio3}'\n")
                f.write(f"file '{modified_audio2}'\n")

            subprocess.run([
                "ffmpeg", "-y", "-loglevel", "quiet", "-f", "concat", "-safe", "0", "-i", concat_list_path, "-c", "copy", combined_audio
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            os.remove(concat_list_path)

        cmd = [
            "ffmpeg", "-y", "-loglevel", "quiet", "-i", video_path, "-i", combined_audio,
            "-filter_complex",
            f"[0:v]drawtext=text='{str(name_text).capitalize()}':enable='between(t\\,11\\,11.76)':x=(w-text_w)/2:y=(h-text_h)/2:fontfile='{BASE_DIR}/app/assets/font/source.otf':fontcolor=black:fontsize=64[vout]",
            "-map", "[vout]", "-map", "1:a", "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-shortest", file_name
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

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
        for temp_file in [insert_temp, temp_audio1, temp_audio2, modified_audio1, modified_audio2, combined_audio, modified_audio3]:
            if temp_file and os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                    logger.info(f"Временный файл {temp_file} удален.")
                except Exception as e:
                    logger.error(f"Ошибка при удалении временного файла {temp_file}: {e}")