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

## Counters

Silly tallies for chat, in any game: open **Counters** from the launcher, or press **Ctrl+Alt+N** over your game for a
small card that makes one for the game in front. A counter goes up from any of:

- **a key or mouse button**, counted only while that game is the window in front (a held key counts once, or with "taps only" not at all, so holding Space to sprint isn't a roll; typing in
  the game's chat isn't counted). Only the keys you pick are looked at; nothing is recorded and nothing is sent to the game.
- **your own hotkey**, for things no key can detect (a great drop).
- **a Twitch chat command** like `!tink` (each chatter counts once per 30 seconds). Chat is read anonymously; no account,
  login or app registration.

Path of Exile 2 comes with Rolls, Life and Mana flasks downed, the Inventory management minigame and Loot goblin
(Ctrl+Alt+L or `!tink`). Every hotkey can be changed in Settings → Hotkeys. Overlays: `/overlay/counters` (card 320×240,
strip 880×90), in the game's own look (`skin=game`) or your theme (`skin=theme`).

## Aspirant's Record

If you have [Aspirant's Record](https://github.com/klovnary/aspirantsrecord), Stream Gear starts it hidden when Path of
Exile 2 opens and shows its map card (`/overlay/poe-map`, card 400×480, strip 1100×120): map timer, last maps, deaths and your PoE2 counters in one box (`&counters=0` leaves them out),
in the PoE look or your theme. Deaths also make moments ("Rolled right into it"), and a new character resets the counters.

## Look

Settings → **Look** has three muted, tonal themes: **Slate** (cool blue-greys), **Sage** (soft green-greys) and **Clay** (warm taupe). Picking one recolours every window and the Now Playing overlay straight away. Text is set in [Inter](https://rsms.me/inter/) (SIL Open Font License, bundled).

## Now Playing in OBS

**Browser Source (best):** in Settings, under Spotify, drag **Card** or **Wide strip** onto the OBS preview. OBS adds it as a see-through Browser Source, already named and sized (the launcher's **Now Playing → OBS** button does the same for the strip). Click instead to copy the link.

**Keep it sharp:** don't resize the source with the red handles. Set the size you want on screen in the source's **Properties** (Width × Height, keeping the shape: strip about 8:1, e.g. 640 × 80; card about 3:1, e.g. 330 × 112), then right-click → Transform → **Reset Transform**. The overlay draws its text at exactly that size, so OBS shows it pixel for pixel. Scaling it in OBS, up or down, is what makes text soft or jagged.

It follows the theme you pick in Settings → Look (Slate, Sage or Clay), changing live in OBS: a dark blurred backing plate, outlined text that reads over bright scenes, and long titles shrink (or wrap on the card) instead of being cut off. Options on the end of the link: `&bg=none` (no plate) or `&bg=solid`, `&hidepaused=1`, `&art=0`, `&toast=1` (pop-up when the song changes). It fades out when nothing is playing or the app is closed.

**Or Window Capture:** click the **Spotify** tile (or Ctrl+Alt+1) to open the Now Playing window, then add an OBS **Window Capture** source for `[CircusStreamGear.exe]: Now Playing - Stream Gear`. Keep it open, not minimized. Drag it wide for the strip, squarer for the card.

Only pages on this PC can talk to the app: other websites are refused.

Keeping music out of your VODs: turn on OBS's **Twitch VOD Track** (Settings → Output), capture Spotify as its own Application Audio source, and untick the VOD track for it in Advanced Audio Properties.

## Run from source

1. Install Python 3.12 or newer (3.14 is fine). Tick "Add python.exe to PATH".
2. Double-click `run.bat`. The first start sets everything up.

Add `--browser` to open the pages in your browser instead of app windows. Tests: `.venv\Scripts\python -m pytest -q`

## Releases

Bump `__version__` in `circus/__init__.py` and push to `main`. GitHub Actions builds the .exe and publishes it as a release, and installed copies update to it.
