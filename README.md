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

**Browser Source (best):** in Settings, under Spotify, drag **Card** or **Wide strip** onto the OBS preview. OBS adds it as a see-through Browser Source, already named and sized at double resolution (the launcher's **Now Playing → OBS** button does the same for the strip). Click instead to copy the link.

**Keep it sharp:** shrink the source in OBS rather than making its own size smaller. If you add it by hand, set the Browser Source's Width × Height to **1760 × 220** (strip) or **880 × 300** (card), then resize it on the preview with the red handles. A smaller Browser Source size draws the text small and OBS stretches it, which looks pixelated.

It has the same look as Aspirant's Record's stream overlay: a dark blurred backing plate, outlined text that reads over bright scenes, and long titles shrink (or wrap on the card) instead of being cut off. Options on the end of the link: `&bg=none` (no plate) or `&bg=solid`, `&hidepaused=1`, `&art=0`, `&toast=1` (pop-up when the song changes). It fades out when nothing is playing or the app is closed.

**Or Window Capture:** click the **Spotify** tile (or Ctrl+Alt+1) to open the Now Playing window, then add an OBS **Window Capture** source for `[CircusStreamGear.exe]: Now Playing - Stream Gear`. Keep it open, not minimized. Drag it wide for the strip, squarer for the card.

Only pages on this PC can talk to the app: other websites are refused.

Keeping music out of your VODs: turn on OBS's **Twitch VOD Track** (Settings → Output), capture Spotify as its own Application Audio source, and untick the VOD track for it in Advanced Audio Properties.

## Run from source

1. Install Python 3.12 or newer (3.14 is fine). Tick "Add python.exe to PATH".
2. Double-click `run.bat`. The first start sets everything up.

Add `--browser` to open the pages in your browser instead of app windows. Tests: `.venv\Scripts\python -m pytest -q`

## Releases

Bump `__version__` in `circus/__init__.py` and push to `main`. GitHub Actions builds the .exe and publishes it as a release, and installed copies update to it.
