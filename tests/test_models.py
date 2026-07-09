from quote_video.models import QuoteBatch, QuoteDraft


def test_quote_batch_validation() -> None:
    batch = QuoteBatch.model_validate(
        {
            "items": [
                {
                    "topic": "古诗哲思",
                    "hook": "很喜欢这句",
                    "quote": "行到水穷处，坐看云起时。",
                    "source": "王维《终南别业》",
                    "annotation": "走到尽头时先稳住心境，转机常在从容之间。",
                    "closing": "转机常在从容处。",
                    "tts_script": "行到水穷处，坐看云起时。出自王维《终南别业》。走到看似无路的时候，不妨先稳住心境。",
                    "wallpaper_prompt": "生成完整竖版壁纸，暗红底白字，毛体横排。",
                    "visual_mood": "沉静，通透，东方质感",
                }
            ]
        }
    )
    assert isinstance(batch.items[0], QuoteDraft)
    assert batch.items[0].topic == "古诗哲思"
