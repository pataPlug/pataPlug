import pytest
from fastapi import HTTPException
from app.modules.ppay.daraja import phone
from app.modules.nenva.tools import TOOL_DEFINITIONS, SERVICE_KEYS

@pytest.mark.parametrize("value,expected", [
    ("0712345678", "254712345678"),
    ("+254712345678", "254712345678"),
    ("254712345678", "254712345678"),
    ("712345678", "254712345678"),
])
def test_kenyan_phone_normalization(value, expected):
    assert phone(value) == expected

@pytest.mark.parametrize("value", ["12345", "07123", "2541123456789", ""])
def test_reject_invalid_phone(value):
    with pytest.raises(HTTPException):
        phone(value)

def test_nenva_tools_are_confirmation_gated():
    names = {item["function"]["name"] for item in TOOL_DEFINITIONS}
    assert names == {"search_marketplace", "prepare_service_request"}
    assert "ppay" not in SERVICE_KEYS
