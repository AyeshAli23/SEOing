from seo_toolkit.text import count_phrase, normalize, top_repeated_phrases


def test_normalize_removes_diacritics_and_unifies_alef():
    assert normalize("مُقيِمٌ") == normalize("مقيم")
    assert normalize("أحمد إبراهيم آمن") == "احمد ابراهيم امن"


def test_normalize_unifies_alef_maqsura_and_tatweel():
    assert normalize("مستشفى") == normalize("مستشفي")
    assert normalize("تـقـنـين") == "تقنين"


def test_count_phrase_matches_whole_words_only():
    text = "منشآت كبرى ومنشآت صغرى"
    assert count_phrase(text, "منشآت") == 2
    assert count_phrase("منشاتنا جيدة", "منشآت") == 0


def test_count_phrase_handles_multi_word_phrases():
    text = "تتبع المركبات ثم تتبع المركبات مرة أخرى"
    assert count_phrase(text, "تتبع المركبات") == 2


def test_top_repeated_phrases_sorted_by_count():
    text = "نظام تتبع نظام تتبع نظام تتبع خدمة أخرى"
    result = top_repeated_phrases(text, size=2, min_count=3)
    assert result[0] == ("نظام تتبع", 3)


def test_empty_phrase_counts_zero():
    assert count_phrase("نص", "") == 0
