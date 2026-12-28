# PulseClick

A small, modern autoclicker for Windows. Dark UI, global hotkey, no third-party dependencies.

![PulseClick window](docs/screenshot.png)

## Features

- Interval from 1 ms to 24 hours, with an optional random offset
- Left, right or middle button; single or double click
- Run until stopped, or for a set number of clicks
- Click at the cursor or at a fixed point (**Pick point** records it after 3 seconds)
- Rebindable global start/stop hotkey (default **F6**)
- Optional always-on-top, and your settings are remembered
- Never clicks its own window

## Run

Needs Windows 10 or 11 and Python 3.10+.

```powershell
python -m pulseclick
```

## Build a standalone .exe

This installs PyInstaller and writes `dist\PulseClick.exe`.

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

## Notes

- Windows does not let a normal program send clicks to apps running as administrator.
  Run PulseClick as administrator if you need that.
- With a fixed point, the cursor is moved there on every click, so stop with the hotkey.
- Very short intervals are limited by Windows timer precision and by how fast the target app
  handles input.
- Many games and websites forbid autoclickers. Check the rules before using one.

## Tests

```powershell
python -m unittest
```

Settings are stored in `%APPDATA%\PulseClick\settings.json`.

## License

[MIT](LICENSE)
