import asyncio
import os
import tempfile
from pathlib import Path
from urllib.parse import unquote_plus
from uuid import UUID

import boto3

from .ffmpeg import FfmpegRenderer

s3 = boto3.client("s3")


def handler(event, context):
    for record in event["Records"]:
        bucket, key = record["s3"]["bucket"]["name"], unquote_plus(record["s3"]["object"]["key"])
        # El ID queda en la dirección pública del video: tiene que ser aleatorio (regla 5).
        session_id = str(UUID(Path(key).stem, version=4))
        if session_id != Path(key).stem:
            raise ValueError("el ID de la toma no es un UUID aleatorio")
        with tempfile.TemporaryDirectory() as data_dir:
            folder = Path(data_dir) / session_id
            folder.mkdir()
            s3.download_file(bucket, key, str(folder / "raw.mp4"))
            final = asyncio.run(FfmpegRenderer(Path(data_dir)).render(session_id))
            s3.upload_file(final, os.environ["FINAL_BUCKET"], f"final/{session_id}.mp4", ExtraArgs={"ContentType": "video/mp4"})
