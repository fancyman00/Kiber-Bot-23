from functools import partial
from moviepy import VideoFileClip, TextClip, CompositeVideoClip

from config import BASE_DIR



def overlay_text_on_video(video_path, text):
    video_clip = VideoFileClip(video_path)
    video_duration = 0.76

    def translate(t, start_pos, end_pos):
        if abs(t - video_duration) < 0.001:
            return end_pos

        x = int(start_pos[0] + t / video_duration * (end_pos[0] - start_pos[0]))
        y = int(start_pos[1] + t / video_duration * (end_pos[1] - start_pos[1]))

        return (x, y)

    start_pos = (0, 0)
    end_pos = (-5, 0)

    partial_translate = partial(translate, start_pos=start_pos, end_pos=end_pos)

    text_clip = (
        TextClip(
            text=text,
            font_size=24,
            color="black",
            font=f"{BASE_DIR}/app/assets/font/source.OTF",
            size=video_clip.size,
        )
        .with_position(partial_translate)
        .with_start(11)
        .with_duration(video_duration)
    )

    def rotate_angle(t, fps):
        if t == 0:
            return 0
        return 3.5 * (t + 1 / fps) / video_duration

    text_clip = text_clip.rotated(lambda t: rotate_angle(t, 60))

    final_clip = CompositeVideoClip([video_clip, text_clip])

    return final_clip
