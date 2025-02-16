from moviepy import ImageClip, TextClip, CompositeVideoClip

def overlay_text(image_path, text, position, angle, font_size=50, color='black', font="C:/Windows/Fonts/arial.ttf"):
    """
    Накладывает текст на изображение по указанным координатам и углу поворота.
    
    :param image_path: Путь к изображению
    :param text: Текст для наложения
    :param position: Кортеж (x, y) — координаты текста
    :param angle: Угол поворота текста в градусах
    :param font_size: Размер шрифта
    :param color: Цвет текста
    :param font: Шрифт текста
    :return: Объект CompositeVideoClip с наложенным текстом
    """
    # Загружаем изображение
    image = ImageClip(image_path)
    print(image.size)
    # Создаем текстовый клип
    text_clip = (TextClip(text=text, font_size=font_size, color=color, font=font, size=image.size)
                 .with_position(position)
                 .with_duration(10)  # Длительность клипа, важно для CompositeVideoClip
                 )
    text_clip = text_clip.resized(1.5)

    # Поворачиваем
    text_clip = text_clip.rotated(angle)

    # Уменьшаем обратно
    text_clip = text_clip.resized(0.7)
    # Накладываем текст на изображение
    final_clip = CompositeVideoClip([image, text_clip])
    
    return final_clip

# Пример использования
clip = overlay_text("background.jpg", "Привет, мир!", (-20, -90), -8)
import numpy as np

frame = clip.get_frame(0)  # Получаем кадр
rgb_frame = frame[:, :, :3]  # Убираем альфа-канал
from PIL import Image
Image.fromarray(np.uint8(rgb_frame)).save("output.jpg")
