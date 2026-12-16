from app.core.subtitles import validate_srt


def test_valid_srt():
    sample = "1\n00:00:01,000 --> 00:00:03,000\nမင်္ဂလာပါ။\n"
    ok, message = validate_srt(sample)
    assert ok
    assert "1 subtitle cue" in message


def test_empty_srt():
    ok, message = validate_srt("  ")
    assert not ok
    assert "empty" in message.lower()


def test_invalid_timestamp():
    sample = "1\n00:00:01 --> 00:00:03\nစာတန်း\n"
    ok, _ = validate_srt(sample)
    assert not ok


def test_multiple_cues():
    sample = '1\\n00:00:01,000 --> 00:00:02,000\\nတစ်\\n\\n2\\n00:00:02,000 --> 00:00:03,000\\nနှစ်\\n'
    ok, message = validate_srt(sample)
    assert ok
    assert '2 subtitle cue' in message
