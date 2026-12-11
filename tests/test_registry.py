from policypilot.registry import normalize_path, reconcile

# a tiny fake registry keyed by normalised path
REG = {
    normalize_path("policy-portal/Policies/POL-001 x v4.pdf"): {
        "path": "policy-portal/Policies/POL-001 x v4.pdf",
        "source_system": "PolicyHub",
        "doc_id": "POL-001",
        "title": "Consumer Error Resolution Policy",
        "version": "4",
        "status": "active",
        "effective_date": "2022-01-01",
        "owner": "Dana Whitfield",
        "last_modified": "2022-02-01",
    },
    normalize_path("sharepoint/JA-114 blank status.docx"): {
        "path": "sharepoint/JA-114 blank status.docx",
        "source_system": "SharePoint",
        "doc_id": "JA-114",
        "title": "Job Aid",
        "version": "1",
        "status": "",
        "effective_date": "",
        "owner": "",
        "last_modified": "",
    },
}


def test_match_uses_registry_metadata():
    m = reconcile("policy-portal/Policies/POL-001 x v4.pdf", "POL-001", 4, REG)
    assert m["registry_matched"] is True
    assert m["doc_id"] == "POL-001"
    assert m["version"] == 4
    assert m["status"] == "active"
    assert m["effective_date"] == "2022-01-01"
    assert m["notes"] == ""


def test_unmatched_flags_and_defaults():
    m = reconcile("nowhere/missing.docx", "XYZ-9", None, REG)
    assert m["registry_matched"] is False
    assert m["doc_id"] == "XYZ-9"
    assert m["version"] == 1  # default when absent
    assert "no registry row" in m["notes"]


def test_documents_win_on_doc_id_mismatch():
    m = reconcile("policy-portal/Policies/POL-001 x v4.pdf", "POL-999", 4, REG)
    assert m["doc_id"] == "POL-999"  # the document wins
    assert "doc_id mismatch" in m["notes"]


def test_blank_status_and_date_are_noted():
    m = reconcile("sharepoint/JA-114 blank status.docx", "JA-114", None, REG)
    assert m["status"] is None
    assert m["effective_date"] is None
    assert "blank status" in m["notes"]
    assert "blank effective_date" in m["notes"]
    assert m["version"] == 1  # from registry "1"
