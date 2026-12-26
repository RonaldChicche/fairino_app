from pathlib import Path


class FakeCamera:
    def __init__(self, confirms: bool = True, accepts_settings: bool = True):
        self.confirms, self.accepts_settings, self.recording, self.calls = confirms, accepts_settings, False, []

    async def prepare(self) -> None:
        if not self.accepts_settings:
            raise RuntimeError("la cámara no quedó en 4K a 120 fps")

    async def start_recording(self) -> None:
        self.calls.append("start")
        self.recording = self.confirms

    async def is_recording(self) -> bool:
        return self.recording

    async def stop_recording(self) -> None:
        self.calls.append("stop")
        self.recording = False

    async def last_clip(self) -> str:
        return "100GOPRO/GX010000.MP4"

    async def download(self, clip: str, dest: Path) -> None:
        dest.write_bytes(b"fake")
