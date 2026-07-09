from quote_video.clients.deepseek import _build_fixed_tts_script


def test_build_fixed_tts_script() -> None:
    template = "{quote}\n出自：{source}\n释义：{annotation}\n"
    result = _build_fixed_tts_script(
        "行到水穷处，坐看云起时",
        "王维《终南别业》",
        "走到尽头时先稳住心境，转机常在从容之间",
        template,
    )
    assert result == "行到水穷处，坐看云起时。出自：王维《终南别业》。释义：走到尽头时先稳住心境，转机常在从容之间。"
