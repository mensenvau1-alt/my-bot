"""Bot wiring and channel post rendering tests (no network)."""

from app.bot import keyboards
from app.core.config import settings
from app.bot.handlers import router
from app.models import Anime, Genre
from app.services.posting import render_anime_caption, render_episode_caption


def test_bot_router_registers():
    # The full dispatcher is built and fed updates in tests/test_admin_bot_flow.py.
    # A global router can only be attached to one dispatcher, so check it is wired up.
    assert router.name == "main"
    assert router.message.handlers or router.callback_query.handlers


def test_main_menu_keyboard_has_webapp_link(monkeypatch):
    # https URL -> Mini App button is shown.
    monkeypatch.setattr(settings, "miniapp_url", "https://app.example.com")
    markup = keyboards.main_menu()
    buttons = [button for row in markup["inline_keyboard"] for button in row]
    assert any("url" in button for button in buttons)
    assert any(button.get("callback_data") == "check_sub" for row in keyboards.subscribe_keyboard([])["inline_keyboard"] for button in row)


def test_localhost_miniapp_link_is_hidden(monkeypatch):
    # Telegram rejects localhost URLs, so the button must be left out.
    monkeypatch.setattr(settings, "miniapp_url", "http://localhost:3000")
    assert keyboards.has_public_miniapp() is False
    markup = keyboards.main_menu()
    buttons = [button for row in markup["inline_keyboard"] for button in row]
    assert not any("url" in button for button in buttons)


def test_anime_caption_contains_metadata():
    anime = Anime(
        id=1, slug="test-anime", title="Test Anime", alt_title="Tesuto",
        description="A test story", year=2025, rating=8.5, episodes_total=12,
        status="ongoing", genres=[Genre(name="Action", slug="action")],
    )
    caption = render_anime_caption(anime)
    assert "Test Anime" in caption
    assert "8.5" in caption
    assert "Action" in caption
    assert "<b>" in caption


def test_caption_escapes_html():
    anime = Anime(id=2, slug="x", title="A < B & C", description="<script>", year=2024, rating=7.0,
                  episodes_total=1, status="completed", genres=[])
    caption = render_anime_caption(anime)
    assert "<script>" not in caption
    assert "&lt;script&gt;" in caption


def test_episode_caption():
    anime = Anime(id=3, slug="e", title="Show", year=2024, rating=9.0, episodes_total=2,
                  status="ongoing", genres=[])
    episode = type("E", (), {"number": 2, "title": "Second", "description": "Part two"})()
    caption = render_episode_caption(anime, episode)
    assert "Episode 2" in caption
    assert "Part two" in caption


def test_webhook_requires_bot_token(client):
    from app.core.config import settings

    resp = client.post(f"/api/bot/webhook/{settings.webhook_secret}", json={})
    assert resp.status_code == 503
    assert client.post("/api/bot/webhook/wrong", json={}).status_code == 403
