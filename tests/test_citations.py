import pytest

from sebi_rag.citations import provision_labels
from sebi_rag.parsing import find_sections


def citations(text):
    return provision_labels(text, find_sections(text))


def test_normal_regulations_are_unchanged():
    assert citations("30. (1) A.\n30A. (1) B.\n31. (1) C.\n") == [
        "Regulation 30",
        "Regulation 30A",
        "Regulation 31",
    ]


def test_numbered_paragraph_in_a_schedule_is_a_schedule_item():
    text = "30. (1) A.\nSCHEDULE III \nPART A\n7. Change in directors.\n"
    assert citations(text)[-1] == "Schedule III, item 7"


def test_footnote_date_keeps_the_provision_it_interrupts():
    text = "33. (1) Results.\n01.04.2016. \n362 Substituted.\n34. (1) Report.\n"
    assert citations(text) == ["Regulation 33", "Regulation 33", "Regulation 34"]


def test_lower_number_is_treated_as_quoted_text():
    text = "57. (1) Old.\n58. (1) Current.\n57. (1) Quoted in a footnote.\n59. (1) Next.\n"
    assert citations(text) == ["Regulation 57", "Regulation 58", "Regulation 58", "Regulation 59"]


@pytest.mark.pdf
def test_labels_on_the_real_pdf(real_chunks):
    by_id = {chunk.id: chunk for chunk in real_chunks}
    assert by_id["LODR_2015_64"].citation == "Regulation 30"
    assert by_id["LODR_2015_252"].section == "Regulation 7"
    assert by_id["LODR_2015_252"].citation == "Schedule III, item 7"
    assert by_id["LODR_2015_469"].citation == "Schedule XI, item 2; Schedule XII"
    changed = [c for c in real_chunks if c.section.lower() != c.citation.lower()]
    assert len(changed) == 236
