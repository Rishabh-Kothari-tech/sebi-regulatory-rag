from sebi_rag.parsing import find_sections


def labels(text):
    return [section.label for section in find_sections(text)]


def test_finds_regulations_and_schedules():
    text = "30. (1) Disclose.\n31A. (1) Reclassify.\nSCHEDULE III \nPart A\n"
    assert labels(text) == ["Regulation 30", "Regulation 31A", "Schedule Iii"]


def test_sections_cover_the_text_after_the_first_heading():
    text = "Preamble\n1. (1) One.\n2. (1) Two.\n"
    sections = find_sections(text)
    assert sections[0].start == text.index("1.")
    assert sections[0].end == sections[1].start
    assert sections[-1].end == len(text)


def test_text_without_headings_is_one_unclassified_section():
    assert labels("Nothing structured here.") == ["Unclassified"]


def test_reference_inside_a_sentence_is_not_a_heading():
    assert labels("1. (1) As required under regulation 30. The entity shall act.\n") == [
        "Regulation 1"
    ]


def test_known_limitation_footnote_dates_look_like_headings():
    """Documents a real weakness of the regex; 19 headings in the PDF are dates like this."""
    assert labels("33. (1) Results.\n01.04.2016. \n362 Substituted.\n") == [
        "Regulation 33",
        "Regulation 01",
    ]
