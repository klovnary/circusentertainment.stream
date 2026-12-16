import json

from circus import config, twitch
from circus.config import Settings
from circus.updater import version_tuple


def test_no_channel_ships_with_the_app():
    assert config.DEFAULTS["twitch_channel"] == ""
    assert config.DEFAULTS["obs_path"] == ""


def test_settings_save_and_reload(tmp_path):
    p = tmp_path / "settings.json"
    s = Settings(p)
    s["twitch_channel"] = "somebody"
    again = Settings(p)
    assert again["twitch_channel"] == "somebody"
    assert again["launcher"] == {"x": None, "y": None}


def test_broken_settings_fall_back(tmp_path):
    p = tmp_path / "settings.json"
    p.write_text("{nope", encoding="utf-8")
    assert Settings(p)["twitch_channel"] == ""


def test_old_settings_get_new_keys(tmp_path):
    p = tmp_path / "settings.json"
    p.write_text(json.dumps({"twitch_channel": "abc", "chat": {"width": 400}}), encoding="utf-8")
    s = Settings(p)
    assert s["chat"]["width"] == 400 and s["chat"]["height"] == 640
    assert s["start_set"] == ["spotify", "obs", "twitch"]


def test_clean_channel():
    assert twitch.clean_channel("https://www.twitch.tv/SomeName/") == "somename"
    assert twitch.clean_channel("twitch.tv/abc_123?sr=a") == "abc_123"
    assert twitch.clean_channel("@Streamer") == "streamer"
    assert twitch.clean_channel("not a name!") == ""
    assert twitch.clean_channel("") == ""


def test_urls():
    assert twitch.channel_url("abc") == "https://www.twitch.tv/abc"
    assert twitch.chat_url("abc") == "https://www.twitch.tv/popout/abc/chat?popout="
    assert twitch.manager_url("abc") == "https://dashboard.twitch.tv/u/abc/stream-manager"


def test_version_compare():
    assert version_tuple("v0.1.10") > version_tuple("0.1.9")


def test_themes_complete_and_default():
    from circus.config import DEFAULTS
    from circus.ui.theme import KEYS, THEMES, theme, theme_style
    assert DEFAULTS["theme"] in THEMES
    for name, t in THEMES.items():
        for k in KEYS:
            assert t[k].startswith("#") and len(t[k]) == 7, (name, k)
    assert theme("nonsense") == THEMES["slate"]          # an old or broken setting falls back
    assert "--accent:#94aa95" in theme_style("sage")
