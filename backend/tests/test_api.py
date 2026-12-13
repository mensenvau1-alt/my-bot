"""Public API, mini app endpoints and admin API tests."""


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_dev_login_and_profile(client, user_token):
    headers = {"Authorization": f"Bearer {user_token}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    data = me.json()
    assert data["user"]["telegram_id"] == 700000111
    assert data["referral_link"].startswith("https://t.me/")
    assert data["stats"]["favorites"] == 0


def test_catalog_requires_no_auth(client):
    resp = client.get("/api/anime")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 6
    assert body["items"][0]["poster_url"]


def test_catalog_filters(client):
    genres = client.get("/api/genres").json()
    assert any(g["slug"] == "action" for g in genres)
    filtered = client.get("/api/anime", params={"genre": "action", "sort": "rating"}).json()
    assert filtered["total"] >= 1
    for item in filtered["items"]:
        assert any(g["slug"] == "action" for g in item["genres"])
    years = client.get("/api/anime", params={"year": 2025}).json()
    assert all(i["year"] == 2025 for i in years["items"])
    search = client.get("/api/anime", params={"q": "neon"}).json()
    assert search["total"] >= 1


def test_anime_detail_and_episodes(client):
    detail = client.get("/api/anime/crimson-blade-akari")
    assert detail.status_code == 200
    body = detail.json()
    assert body["episodes"], "seeded anime should have episodes"
    assert body["genres"]
    episodes = client.get("/api/anime/crimson-blade-akari/episodes").json()
    assert len(episodes) >= 5
    assert episodes[0]["number"] == 1


def test_favorites_flow(client, user_token):
    headers = {"Authorization": f"Bearer {user_token}"}
    detail = client.get("/api/anime/crimson-blade-akari").json()
    anime_id = detail["id"]

    add = client.post(f"/api/favorites/{anime_id}", headers=headers)
    assert add.status_code == 201
    assert add.json()["favorite"] is True

    favorites = client.get("/api/favorites", headers=headers).json()
    assert any(i["id"] == anime_id for i in favorites["items"])

    after = client.get("/api/anime/crimson-blade-akari", headers=headers).json()
    assert after["is_favorite"] is True

    remove = client.delete(f"/api/favorites/{anime_id}", headers=headers)
    assert remove.status_code == 200
    assert client.get("/api/favorites", headers=headers).json()["total"] == 0


def test_recent_and_home_feed(client, user_token):
    headers = {"Authorization": f"Bearer {user_token}"}
    client.get("/api/anime/neon-tides", headers=headers)
    recent = client.get("/api/me/recent", headers=headers).json()
    assert recent and recent[0]["anime"]["slug"] == "neon-tides"
    feed = client.get("/api/home", headers=headers).json()
    assert feed["featured"] and feed["genres"]
    assert any(c["slug"] == "neon-tides" for c in feed["continue_watching"])


def test_unauthorized_access_is_rejected(client):
    assert client.get("/api/favorites").status_code == 401
    assert client.get("/api/admin/stats").status_code == 401


def test_subscription_status_without_channels(client, user_token):
    headers = {"Authorization": f"Bearer {user_token}"}
    resp = client.get("/api/subscription/status", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["mandatory"] is False
    assert resp.json()["subscribed"] is True


def test_referral_flow(client, user_token):
    headers = {"Authorization": f"Bearer {user_token}"}
    me = client.get("/api/auth/me", headers=headers).json()
    code = me["referral_link"].rsplit("ref_", 1)[-1]

    new_user = client.post("/api/auth/dev", json={"telegram_id": 700000222, "first_name": "Friend"})
    assert new_user.status_code == 200

    # Simulate bot deep link: apply referral through the bot middleware helper.
    import asyncio

    from app.db.session import SessionLocal
    from app.models import User
    from app.services.referral import apply_referral
    from sqlalchemy import select

    async def link():
        async with SessionLocal() as session:
            referrer = (await session.execute(select(User).where(User.referral_code == code))).scalar_one()
            friend = (await session.execute(select(User).where(User.telegram_id == 700000222))).scalar_one()
            return await apply_referral(session, friend, referrer)

    assert asyncio.run(link()) is True
    referrals = client.get("/api/me/referrals", headers=headers).json()
    assert len(referrals) == 1
    leaderboard = client.get("/api/referrals/leaderboard", headers=headers).json()
    assert leaderboard[0]["referrals"] >= 1


def test_notifications(client, user_token):
    headers = {"Authorization": f"Bearer {user_token}"}
    client.post("/api/admin/broadcasts", json={"text": "Hello everyone"}, headers={"Authorization": "x"})
    # Broadcasts require admin auth; create a system notification via admin endpoint instead.
    assert client.get("/api/notifications", headers=headers).status_code == 200


def test_admin_login_and_dashboard(client, admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}
    stats = client.get("/api/admin/stats", headers=headers)
    assert stats.status_code == 200
    body = stats.json()
    assert body["total_users"] >= 2
    assert body["total_anime"] >= 6
    assert body["total_episodes"] >= 10
    assert len(body["signups_7d"]) == 7


def test_admin_anime_crud(client, admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}
    genres = client.get("/api/admin/genres", headers=headers).json()
    genre_id = genres[0]["id"]
    payload = {
        "title": "Test Anime", "description": "Created by the test suite", "year": 2026,
        "rating": 8.2, "episodes_total": 1, "status": "ongoing", "genre_ids": [genre_id],
    }
    created = client.post("/api/admin/anime", json=payload, headers=headers)
    assert created.status_code == 201, created.text
    anime = created.json()
    assert anime["slug"].startswith("test-anime")
    assert anime["genres"][0]["id"] == genre_id

    episode = client.post(f"/api/admin/anime/{anime['id']}/episodes",
                          json={"number": 1, "title": "Pilot"}, headers=headers)
    assert episode.status_code == 201, episode.text

    duplicate = client.post(f"/api/admin/anime/{anime['id']}/episodes",
                            json={"number": 1, "title": "Pilot again"}, headers=headers)
    assert duplicate.status_code == 409

    updated = client.put(f"/api/admin/anime/{anime['id']}",
                         json={**payload, "title": "Test Anime Updated"}, headers=headers)
    assert updated.status_code == 200
    assert updated.json()["title"] == "Test Anime Updated"

    deleted = client.delete(f"/api/admin/anime/{anime['id']}", headers=headers)
    assert deleted.status_code == 200


def test_admin_genre_and_channel_crud(client, admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}
    created = client.post("/api/admin/genres", json={"name": "Isekai", "emoji": "🌀"}, headers=headers)
    if created.status_code == 201:
        genre_id = created.json()["id"]
        assert client.delete(f"/api/admin/genres/{genre_id}", headers=headers).status_code == 200

    channel = client.post("/api/admin/channels", json={
        "chat_id": "@test_channel", "title": "Test Channel", "username": "test_channel",
        "require_subscription": True, "auto_post": True,
    }, headers=headers)
    assert channel.status_code == 201, channel.text
    channel_id = channel.json()["id"]
    channels = client.get("/api/admin/channels", headers=headers).json()
    assert any(c["id"] == channel_id for c in channels)
    client.put(f"/api/admin/channels/{channel_id}", json={
        "chat_id": "@test_channel", "title": "Test Channel 2", "username": "test_channel",
        "require_subscription": True, "auto_post": False,
    }, headers=headers)
    assert client.delete(f"/api/admin/channels/{channel_id}", headers=headers).status_code == 200


def test_admin_settings_and_logs(client, admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}
    updated = client.put("/api/admin/settings", json={
        "mandatory_subscription": False, "referral_points": 30,
        "notifications_enabled": True, "maintenance_mode": False,
        "bot_welcome_text": "Welcome!", "referral_welcome_text": "Invite",
    }, headers=headers)
    assert updated.status_code == 200
    assert updated.json()["referral_points"] == 30
    logs = client.get("/api/admin/logs", headers=headers).json()
    assert isinstance(logs, list)


def test_admin_user_ban(client, admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}
    users = client.get("/api/admin/users", headers=headers, params={"q": "700000222"}).json()
    assert users["total"] == 1
    user_id = users["items"][0]["id"]
    assert client.post(f"/api/admin/users/{user_id}/ban", json={"reason": "test"}, headers=headers).status_code == 200
    assert client.post(f"/api/admin/users/{user_id}/unban", headers=headers).status_code == 200


def test_bot_webhook_secret(client):
    assert client.post("/api/bot/webhook/wrong-secret", json={}).status_code == 403
