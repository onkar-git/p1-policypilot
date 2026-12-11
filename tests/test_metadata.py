from pathlib import Path

from policypilot.metadata import file_type, parse_doc_id, parse_version


def test_parse_doc_id_basic():
    assert parse_doc_id("POL-001 Consumer Error Resolution Policy v4.pdf") == "POL-001"
    assert parse_doc_id("CPS-SOP-211 Provisional Credit.docx") == "CPS-SOP-211"
    assert parse_doc_id("MEMO-2021-08 Threshold change.docx") == "MEMO-2021-08"
    assert parse_doc_id("CT-2018-01 Compliance Testing.pdf") == "CT-2018-01"
    assert parse_doc_id("EML-001 Question on oral notices.eml") == "EML-001"


def test_parse_doc_id_none_when_no_leading_code():
    assert parse_doc_id("Some random working file.docx") is None


def test_parse_version_suffix():
    assert parse_version("POL-001 Consumer Error Resolution Policy v4.pdf") == 4
    assert parse_version("POL-010 Prepaid Program Policy (FlexCard) v2.pdf") == 2


def test_parse_version_absent_is_none():
    assert parse_version("EML-001 Question on oral notices.eml") is None
    assert parse_version("CPS-SOP-211 Provisional Credit.docx") is None


def test_parse_version_ignores_version_like_text_in_title():
    # "2.0" is not a ' v<N>' token; the real version suffix should win
    assert parse_version("EML-010 ClaimTrack 2.0 clock paused v3.eml") == 3


def test_file_type_lowercased():
    assert file_type(Path("a/b/x.PDF")) == "pdf"
    assert file_type(Path("x.docx")) == "docx"
