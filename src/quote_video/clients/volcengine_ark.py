from __future__ import annotations

import base64
from pathlib import Path

import httpx
from tenacity import retry, stop_after_attempt, wait_fixed


class VolcengineArkClient:
    def __init__(self, base_url: str, api_key: str, model: str, image_size: str, disable_watermark: bool) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.image_size = image_size
        self.disable_watermark = disable_watermark

    @property
    def headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    @retry(stop=stop_after_attempt(2), wait=wait_fixed(1))
    def generate_wallpaper(self, prompt: str, output_path: Path) -> dict:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "response_format": "b64_json",
            "size": self.image_size,
            "stream": False,
            "watermark": not self.disable_watermark,
            "sequential_image_generation": "disabled",
        }
        with httpx.Client(timeout=180.0) as client:
            response = client.post(f"{self.base_url}/images/generations", headers=self.headers, json=payload)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                detail = response.text.strip()
                raise RuntimeError(f"ARK images/generations {response.status_code}: {detail}") from exc
            raw = response.json()

        data = raw.get("data", [])
        if not data:
            raise RuntimeError("ARK image response did not contain any image data.")

        item = data[0]
        if item.get("b64_json"):
            output_path.write_bytes(base64.b64decode(item["b64_json"]))
            return raw

        if item.get("url"):
            with httpx.Client(timeout=180.0) as client:
                image_response = client.get(item["url"])
                image_response.raise_for_status()
                output_path.write_bytes(image_response.content)
            return raw

        raise RuntimeError("ARK image response did not contain b64_json or url.")
