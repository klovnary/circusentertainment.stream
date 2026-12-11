# Circus Entertainment Stream Gear

A small launcher for your stream tools, with one-click buttons and a slim quick bar to keep on screen while you're live.

- **Spotify**: opens the **Now Playing window**, a styled box with the current song, artist, album art and progress. It reads the song from Windows' own media info (the pop-up you get from the volume keys), so it needs no Spotify login or API key.
- **OBS**: opens OBS Studio on this PC (found automatically, or set the path in Settings).
- **Twitch**: opens your default browser to your channel, or to Stream Manager.
- **Twitch Chat**: opens your channel's pop-out chat in its own small window.
- **Start the show**: opens the tools you picked in Settings, then shrinks to the quick bar (song with skip, OBS, Twitch, chat).
- **Hotkeys** that work while a game has focus: Ctrl+Alt+1 Spotify, 2 OBS, 3 Twitch, 4 Chat.

Your Twitch channel and other settings are saved only on your PC (`%APPDATA%\Circus Entertainment Stream Gear\settings.json`). Nothing personal is in this repo, so anyone who downloads the app sets their own channel on first use.

Not affiliated with Spotify, OBS or Twitch.

## Download

Grab `CircusStreamGear.exe` from the [latest release](https://github.com/klovnary/circusentertainment.stream/releases/latest) and run it. It checks this repo for new versions and shows an **Update** button when one is out.

Windows may say "Windows protected your PC" because the app isn't signed yet. Click **More info → Run anyway**.

## Now Playing in OBS

**Window Capture (simplest):**
1. Click the **Spotify** tile (or Ctrl+Alt+1). The Now Playing window opens. Drag it wide and it becomes a long strip; keep it squarer and it's a box (or pick one in Settings).
2. In OBS add a **Window Capture** source and pick `[CircusStreamGear.exe]: Now Playing - Stream Gear`.
3. Keep the window open, not minimized. It can sit behind the game.

**Browser source (see-through, optional):** click **Copy OBS link** and add an OBS **Browser** source with that address, 1920×1080. Options go on the end of the link: `?pos=br` (tl, tr, ml, mr, bl, br), `&layout=long`, `&scale=0.9`, `&hidepaused=0`, `&art=0`.

Keeping music out of your VODs: turn on OBS's **Twitch VOD Track** (Settings → Output), capture Spotify as its own Application Audio source, and untick the VOD track for it in Advanced Audio Properties.

## Run from source

1. Install Python 3.12 or newer (3.14 is fine). Tick "Add python.exe to PATH".
2. Double-click `run.bat`. The first start sets everything up.

Add `--browser` to open the pages in your browser instead of app windows. Tests: `.venv\Scripts\python -m pytest -q`

## Releases

Bump `__version__` in `circus/__init__.py` and push to `main`. GitHub Actions builds the .exe and publishes it as a release, and installed copies update to it.
