from __future__ import annotations

import base64
import json
import mimetypes
from pathlib import Path

import httpx
from tenacity import retry, stop_after_attempt, wait_fixed

try:
    import dashscope
except ImportError:  # pragma: no cover
    class _MissingMultiModalConversation:
        @staticmethod
        def call(*args, **kwargs):
            raise RuntimeError("dashscope package is not installed")

    class _MissingDashScopeModule:
        MultiModalConversation = _MissingMultiModalConversation

    dashscope = _MissingDashScopeModule()


def _decode_audio_data(data: str) -> bytes:
    if "," in data and data.startswith("data:"):
        data = data.split(",", 1)[1]
    return base64.b64decode(data)


def _audio_data_uri(file_path: Path) -> str:
    mime_type, _ = mimetypes.guess_type(file_path.name)
    audio_mime_type = mime_type or "audio/wav"
    encoded = base64.b64encode(file_path.read_bytes()).decode("ascii")
    return f"data:{audio_mime_type};base64,{encoded}"


class DashScopeClient:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        voice_enrollment_model: str,
        tts_model: str,
        voice_clone_target_model: str,
        preferred_voice_name: str,
        voice_id: str,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.voice_enrollment_model = voice_enrollment_model
        self.tts_model = tts_model
        self.voice_clone_target_model = voice_clone_target_model
        self.preferred_voice_name = preferred_voice_name
        self.voice_id = voice_id

    @property
    def headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    @retry(stop=stop_after_attempt(2), wait=wait_fixed(1))
    def clone_voice(self, audio_path: Path, preferred_name: str | None = None) -> tuple[str, dict]:
        if not audio_path.exists():
            raise FileNotFoundError(f"Missing audio file for voice cloning: {audio_path}")

        payload = {
            "model": self.voice_enrollment_model,
            "input": {
                "action": "create",
                "target_model": self.voice_clone_target_model,
                "preferred_name": preferred_name or self.preferred_voice_name,
                "audio": {"data": _audio_data_uri(audio_path)},
            },
        }
        with httpx.Client(timeout=180.0) as client:
            response = client.post(f"{self.base_url}/services/audio/tts/customization", headers=self.headers, json=payload)
            response.raise_for_status()
            raw = response.json()

        voice_id = raw["output"]["voice"]
        return voice_id, raw

    @retry(stop=stop_after_attempt(2), wait=wait_fixed(1))
    def synthesize(self, text: str, output_path: Path, voice_id: str | None = None) -> dict:
        voice = voice_id or self.voice_id
        if not voice:
            raise ValueError("Missing DashScope voice ID. Run voice-clone or set DASHSCOPE_VOICE_ID.")

        setattr(dashscope, "base_http_api_url", self.base_url)
        response = dashscope.MultiModalConversation.call(
            model=self.tts_model,
            api_key=self.api_key,
            text=text,
            voice=voice,
            stream=False,
        )

        if hasattr(response, "output"):
            output = response.output
            raw = json.loads(json.dumps(response, default=lambda o: getattr(o, "__dict__", str(o))))
        else:
            raw = response
            output = raw.get("output", {})

        audio = None
        if isinstance(output, dict):
            audio = output.get("audio")
        else:
            audio = getattr(output, "audio", None)

        if isinstance(audio, dict) and audio.get("data"):
            output_path.write_bytes(_decode_audio_data(audio["data"]))
            return raw
        if isinstance(audio, dict) and audio.get("url"):
            with httpx.Client(timeout=180.0) as client:
                audio_response = client.get(audio["url"])
                audio_response.raise_for_status()
                output_path.write_bytes(audio_response.content)
            return raw
        if isinstance(audio, str):
            output_path.write_bytes(_decode_audio_data(audio))
            return raw
        raise RuntimeError(f"DashScope TTS response did not contain audio data: {raw}")
