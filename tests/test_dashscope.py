import base64
from types import SimpleNamespace
from unittest.mock import Mock, patch

import quote_video.clients.dashscope as dashscope_module
from quote_video.clients.dashscope import DashScopeClient, _audio_data_uri, _decode_audio_data


def test_decode_audio_data_plain_base64() -> None:
    raw = b"hello-audio"
    encoded = base64.b64encode(raw).decode("ascii")
    assert _decode_audio_data(encoded) == raw


def test_decode_audio_data_data_uri() -> None:
    raw = b"hello-audio"
    encoded = base64.b64encode(raw).decode("ascii")
    wrapped = f"data:audio/wav;base64,{encoded}"
    assert _decode_audio_data(wrapped) == raw


def _client() -> DashScopeClient:
    return DashScopeClient(
        base_url="https://dashscope.aliyuncs.com/api/v1",
        api_key="test",
        voice_enrollment_model="qwen-voice-enrollment",
        tts_model="qwen3-tts-vc-2026-01-22",
        voice_clone_target_model="qwen3-tts-vc-2026-01-22",
        preferred_voice_name="poetry_reader",
        voice_id="voice-id",
    )


def test_audio_data_uri_uses_data_uri_prefix(tmp_path) -> None:
    audio_file = tmp_path / "voice.wav"
    audio_file.write_bytes(b"wav-data")
    payload = _audio_data_uri(audio_file)
    assert payload.startswith("data:audio/x-wav;base64,") or payload.startswith("data:audio/wav;base64,")


def test_clone_voice_posts_audio_payload(tmp_path) -> None:
    audio_file = tmp_path / "voice.wav"
    audio_file.write_bytes(b"wav-data")
    response = SimpleNamespace(json=lambda: {"output": {"voice": "cloned-voice-id"}}, raise_for_status=lambda: None)
    fake_http = Mock()
    fake_http.post.return_value = response
    fake_http.__enter__ = lambda self=fake_http: self
    fake_http.__exit__ = lambda *args: None
    with patch("quote_video.clients.dashscope.httpx.Client", return_value=fake_http):
        voice_id, raw = _client().clone_voice(audio_file, "guanyu")
    assert voice_id == "cloned-voice-id"
    assert raw["output"]["voice"] == "cloned-voice-id"
    _, kwargs = fake_http.post.call_args
    assert kwargs["json"]["model"] == "qwen-voice-enrollment"
    assert kwargs["json"]["input"]["target_model"] == "qwen3-tts-vc-2026-01-22"
    assert kwargs["json"]["input"]["preferred_name"] == "guanyu"
    assert kwargs["json"]["input"]["audio"]["data"].startswith("data:")


def test_synthesize_with_sdk_object_response(tmp_path) -> None:
    raw = b"hello-audio"
    encoded = base64.b64encode(raw).decode("ascii")
    response = SimpleNamespace(output={"audio": {"data": encoded}})
    output = tmp_path / "audio.wav"
    with patch("quote_video.clients.dashscope.dashscope.MultiModalConversation.call", return_value=response):
        raw_response = _client().synthesize("text", output)
    assert output.read_bytes() == raw
    assert "output" in raw_response
    assert getattr(dashscope_module.dashscope, 'base_http_api_url') == 'https://dashscope.aliyuncs.com/api/v1'


def test_synthesize_with_audio_url(tmp_path) -> None:
    response = SimpleNamespace(output={"audio": {"url": "https://example.com/audio.wav"}})
    output = tmp_path / "audio.wav"
    fake_http = Mock()
    fake_http.get.return_value = SimpleNamespace(content=b"wav-bytes", raise_for_status=lambda: None)
    fake_http.__enter__ = lambda self=fake_http: self
    fake_http.__exit__ = lambda *args: None
    with patch("quote_video.clients.dashscope.dashscope.MultiModalConversation.call", return_value=response):
        with patch("quote_video.clients.dashscope.httpx.Client", return_value=fake_http):
            _client().synthesize("text", output)
    assert output.read_bytes() == b"wav-bytes"
