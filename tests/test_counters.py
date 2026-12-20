import time

from circus.counters import POE2, Counters, tidy_command
from circus.keys import format_hotkey, parse_hotkey

GAME = "pathofexile_x64steam.exe"


def make(tmp_path):
    return Counters(tmp_path / "counters.json")


def rolls(c):
    return next(x for x in c.list(POE2) if x["name"] == "Rolls")


def test_poe2_preset_and_key_counts_only_in_game(tmp_path):
    c = make(tmp_path)
    c.on_key(0x20, True, GAME); c.on_key(0x20, False, "")
    c.on_key(0x20, True, "chrome.exe"); c.on_key(0x20, False, "")
    assert rolls(c)["run"] == 1 and rolls(c)["all"] == 1


def test_held_key_counts_once(tmp_path):
    c = make(tmp_path)
    x = c.add(POE2, "Flask spam", key=0x33)
    for _ in range(5):
        c.on_key(0x33, True, GAME)            # key repeat
    c.on_key(0x33, False, "")
    assert c.get(x["id"])["run"] == 1


def test_rolls_count_taps_not_sprint_holds(tmp_path, monkeypatch):
    import circus.counters as m
    c = make(tmp_path)
    now = [1000.0]
    monkeypatch.setattr(m.time, "time", lambda: now[0])
    c.on_key(0x20, True, GAME); now[0] += 0.12; c.on_key(0x20, False, "")      # tap: a roll
    assert rolls(c)["run"] == 1
    c.on_key(0x20, True, GAME)
    for _ in range(10):
        now[0] += 0.1; c.on_key(0x20, True, GAME)                             # held: sprinting
    c.on_key(0x20, False, "")
    assert rolls(c)["run"] == 1


def test_typing_in_chat_does_not_count(tmp_path):
    c = make(tmp_path)
    for vk in (0x0D, 0x20, 0x20, 0x0D, 0x20):  # Enter, space x2 while typing, Enter (send), space
        c.on_key(vk, True, GAME); c.on_key(vk, False, "")
    assert rolls(c)["run"] == 1
    c.on_key(0x0D, True, GAME); c.on_key(0x0D, False, "")
    c.on_key(0x1B, True, GAME); c.on_key(0x1B, False, "")   # Esc closes chat
    c.on_key(0x20, True, GAME); c.on_key(0x20, False, "")
    assert rolls(c)["run"] == 2


def test_ctrl_combos_do_not_count(tmp_path):
    c = make(tmp_path)
    c.on_key(0x11, True, GAME); c.on_key(0x20, True, GAME)
    assert rolls(c)["run"] == 0


def test_chat_command_once_per_chatter_and_merged_popup(tmp_path):
    c = make(tmp_path)
    for user in ("a", "a", "b", "c"):
        c.on_chat(user, "!tink nice drop")
    goblin = next(x for x in c.list(POE2) if x["command"] == "!tink")
    assert goblin["run"] == 3
    chat = [e for e in c.recent_events() if e["kind"] == "chat"]
    assert len(chat) == 1 and "3 chatters" in chat[0]["text"]


def test_milestone_and_reset_and_persist(tmp_path):
    c = make(tmp_path)
    r = rolls(c)
    c.bump(r["id"], 499); c.bump(r["id"], 1)
    assert any(e["kind"] == "milestone" and e["text"].startswith("500") for e in c.recent_events())
    c.reset_run(POE2)
    assert rolls(c)["run"] == 0 and rolls(c)["all"] == 500
    c.save()
    c2 = make(tmp_path)
    assert rolls(c2)["all"] == 500 and rolls(c2)["session"] == 0   # a new session each start


def test_moment_after_roll(tmp_path):
    c = make(tmp_path)
    c.on_key(0x20, True, GAME); c.on_key(0x20, False, "")
    c.on_death()
    assert any(e["text"] == "Rolled right into it" for e in c.recent_events())


def test_new_game_and_hotkeys(tmp_path):
    c = make(tmp_path)
    gid = c.ensure_game("HollowKnight.exe")
    x = c.add(gid, "Jumps", key=0x5A, hotkey="Ctrl+Alt+J", command="Jump!")
    assert c.game_name(gid) == "Hollowknight" and x["command"] == "!jump"
    c.on_key(0x5A, True, "hollowknight.exe")
    assert c.get(x["id"])["run"] == 1
    assert "Ctrl+Alt+J" in c.hotkeys()


def test_hotkey_text():
    assert format_hotkey("ctrl + alt+n") == "Ctrl+Alt+N"
    assert parse_hotkey("N") is None and parse_hotkey("Shift+N") is None   # would steal a game key
    assert format_hotkey("Win+Shift+F5") == "Shift+Win+F5"
    assert tidy_command("  TINK ") == "!tink"


def test_stale_enter_guess_is_cleared_by_a_click(tmp_path):
    c = make(tmp_path)
    c.on_key(0x0D, True, GAME); c.on_key(0x0D, False, "")    # Enter on a menu: we wrongly think chat is open
    c.on_key(0x01, True, GAME); c.on_key(0x01, False, "")    # you click to move: playing again
    c.on_key(0x0D, True, GAME); c.on_key(0x0D, False, "")    # now Enter really opens chat
    c.on_key(0x20, True, GAME); c.on_key(0x20, False, "")
    assert rolls(c)["run"] == 0
