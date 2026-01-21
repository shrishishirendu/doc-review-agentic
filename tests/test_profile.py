import pytest

from dra.core.profile import load_profile


def test_load_profile_generic() -> None:
    profile = load_profile("generic")
    assert profile["name"] == "generic"


def test_load_profile_missing() -> None:
    with pytest.raises(ValueError) as excinfo:
        load_profile("does_not_exist")
    assert "does_not_exist" in str(excinfo.value)
