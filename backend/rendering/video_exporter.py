import os
import shutil
import subprocess
from pathlib import Path


class VideoExporter:
    def export(
        self,
        video_path: str,
        ass_path: str,
        output_dir: str = "storage/exports",
        rotation: int = 0
    ) -> str:

        video_path = Path(video_path).resolve()
        ass_path = Path(ass_path).resolve()

        if not video_path.exists():
            raise FileNotFoundError(f"Video not found: {video_path}")

        if not ass_path.exists():
            raise FileNotFoundError(f"ASS subtitle not found: {ass_path}")

        os.makedirs(output_dir, exist_ok=True)

        template_name = ass_path.stem.replace(
            video_path.stem + "_",
            ""
        )

        output_path = (
            Path(output_dir)
            / f"{video_path.stem}_{template_name}_captioned.mp4"
        ).resolve()

        ffmpeg_path = shutil.which("ffmpeg")

        if ffmpeg_path is None:
            ffmpeg_path = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"

        if not Path(ffmpeg_path).exists():
            raise FileNotFoundError(
                f"ffmpeg-full not found: {ffmpeg_path}"
            )

        ass_filter = f"ass=filename='{ass_path.as_posix()}'"

        # Build filter chain: user rotation first, then ASS overlay
        filters = []
        if rotation == 90:
            filters.append("transpose=1")
        elif rotation == 180:
            filters.append("hflip,vflip")
        elif rotation == 270:
            filters.append("transpose=2")
        filters.append(ass_filter)
        vf = ",".join(filters)

        command = [
            ffmpeg_path,
            "-y",
            "-i",
            str(video_path),

            "-vf",
            vf,

            "-preset",
            "ultrafast",

            "-crf",
            "28",

            "-c:a",
            "copy",

            "-movflags",
            "+faststart",

            str(output_path)
        ]

        print("\n========== FFMPEG COMMAND ==========")
        print(" ".join(command))
        print("====================================\n")

        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        if result.returncode != 0:
            raise RuntimeError(
                f"Video export failed:\n{result.stderr}"
            )

        return str(output_path)
