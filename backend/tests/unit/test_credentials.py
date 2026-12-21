"""Private registry validation uses dummy secrets and zero provider requests."""

import pytest
from custodian.agent.credentials import credential_registry, selected_credential
from custodian.config import Settings
from pydantic import SecretStr, ValidationError


def test_legacy_and_five_extensible_profiles() -> None:
    settings = Settings(
        _env_file=None,
        gemini_api_key=SecretStr("dummy-default"),
        gemini_alternative_api_key=SecretStr("dummy-alternative"),
        gemini_credential_profiles=[
            {"name": name, "api_key": "dummy-" + name, "authorized": True}
            for name in [
                "teammate_1",
                "teammate_2",
                "alternative_1",
                "alternative_2",
                "future_profile",
            ]
        ],
    )
    assert selected_credential(settings, "default").api_key.get_secret_value() == "dummy-default"
    assert (
        selected_credential(settings, "alternative").api_key.get_secret_value()
        == "dummy-alternative"
    )
    assert len([p for p in credential_registry(settings).values() if p.configured]) == 7
    assert selected_credential(settings, "future_profile").authorized
    assert "dummy-future_profile" not in repr(settings)


@pytest.mark.parametrize(
    "profiles",
    [
        [{"name": "bad-name", "api_key": "PRIVATE_VALUE"}],
        [{"name": "same"}, {"name": "same"}],
        [{"name": "default"}],
        [{"name": "alternative"}],
    ],
)
def test_invalid_duplicate_and_reserved_names_hide_input(profiles: list) -> None:
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, gemini_credential_profiles=profiles)
    assert "PRIVATE_VALUE" not in str(error.value)


@pytest.mark.parametrize(
    "config,error",
    [
        ({"name": "teammate_1"}, "credential_unavailable"),
        (
            {"name": "teammate_1", "api_key": "dummy", "authorized": False},
            "credential_not_authorized",
        ),
        (
            {"name": "teammate_1", "api_key": "dummy", "authorized": True, "enabled": False},
            "credential_disabled",
        ),
    ],
)
def test_optional_profiles_and_authorization(config: dict, error: str) -> None:
    settings = Settings(_env_file=None, gemini_credential_profiles=[config])
    with pytest.raises(ValueError, match=error):
        selected_credential(settings, "teammate_1")
    assert not credential_registry(Settings(_env_file=None))["teammate_2"].configured
