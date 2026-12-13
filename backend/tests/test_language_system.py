"""Interface language system: translations, saved preference and dubbing filter."""
from __future__ import annotations

from app.bot import keyboards
from app.i18n import DUBBING_LANGUAGES, normalize_language, t


def test_translations_exist_in_three_languages():
    for key in ("btn_catalog", "welcome_pick", "lbl_dubbing", "ep_missing"):
        uz, ru, en = t("uz", key), t("ru", key), t("en", key)
        assert uz and ru and en
        assert uz != en


def test_unknown_key_and_language_fall_back():
    assert t("xx", "btn_catalog") == t("uz", "btn_catalog")
    assert t("uz", "no_such_key") == "no_such_key"


def test_normalize_language_accepts_telegram_codes():
    assert normalize_language("ru-RU") == "ru"
    assert normalize_language("EN") == "en"
    assert normalize_language("uz-UZ") == "uz"
    assert normalize_language("fr") == "uz"  # unsupported -> default
    assert normalize_language(None) == "uz"


def test_dubbing_languages_are_separate_from_interface_languages():
    assert set(DUBBING_LANGUAGES) == {"uz", "ru", "ja", "en"}


def test_language_keyboard_offers_three_languages():
    rows = keyboards.language_keyboard(None)["inline_keyboard"]
    codes = [row[0]["callback_data"] for row in rows]
    assert codes == ["lang:uz", "lang:ru", "lang:en"]


def test_user_language_is_saved_and_remembered(client, user_token):
    headers = {"Authorization": f"Bearer {user_token}"}
    saved = client.put("/api/me/language", json={"language": "ru"}, headers=headers)
    assert saved.status_code == 200
    assert saved.json()["language"] == "ru"

    me = client.get("/api/auth/me", headers=headers).json()
    assert me["user"]["language"] == "ru"

    # Changing again must stick (no reset on the next request).
    client.put("/api/me/language", json={"language": "en"}, headers=headers)
    assert client.get("/api/auth/me", headers=headers).json()["user"]["language"] == "en"


def test_invalid_language_is_rejected(client, user_token):
    headers = {"Authorization": f"Bearer {user_token}"}
    assert client.put("/api/me/language", json={"language": "de"}, headers=headers).status_code == 422


def test_catalog_filters_by_dubbing_language(client):
    options = client.get("/api/filters").json()
    assert "dubbing_languages" in options

    uz = client.get("/api/anime", params={"dubbing": "uz"}).json()
    assert uz["total"] >= 1
    assert all("uz" in item["dubbing_languages"] for item in uz["items"])

    ja = client.get("/api/anime", params={"dubbing": "ja"}).json()
    assert all("ja" in item["dubbing_languages"] for item in ja["items"])


def test_admin_sets_dubbing_languages(client, admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}
    payload = {
        "title": "Dubbing Test Show",
        "description": "Language test title.",
        "language": "Russian",
        "dubbing_languages": ["ru", "en"],
        "genre_ids": [],
    }
    created = client.post("/api/admin/anime", json=payload, headers=headers)
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["dubbing_languages"] == ["ru", "en"]
    assert body["language"] == "Russian"

    # The interface language is not affected by the anime language fields.
    filtered = client.get("/api/anime", params={"dubbing": "ru"}).json()
    assert any(item["id"] == body["id"] for item in filtered["items"])
