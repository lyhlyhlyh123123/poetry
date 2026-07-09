from pathlib import Path

from quote_video.env_utils import upsert_env_value


def test_upsert_env_value_updates_existing(tmp_path: Path) -> None:
    env_path = tmp_path / ".env"
    env_path.write_text("A=1\nB=2\n", encoding="utf-8")
    upsert_env_value(env_path, "B", "3")
    assert env_path.read_text(encoding="utf-8") == "A=1\nB=3\n"


def test_upsert_env_value_appends_missing(tmp_path: Path) -> None:
    env_path = tmp_path / ".env"
    env_path.write_text("A=1\n", encoding="utf-8")
    upsert_env_value(env_path, "B", "2")
    assert env_path.read_text(encoding="utf-8") == "A=1\nB=2\n"
