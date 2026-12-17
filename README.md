# Drawer Relay

Tap a search bar on Home and start typing in **Pixel Launcher’s own app drawer**. Your launcher searches your apps, including eligible apps in an unlocked Private Space.

[Install](docs/INSTALL.md) · [Try the fixed bottom bar](Pixel-bottom-bar.md) · [Build from source](docs/DEVELOPMENT.md) · [Privacy](docs/PRIVACY.md)

<p align="center">
  <img width="24%" src="docs/images/welcome.png" alt="Setup guide detecting Pixel Launcher">
  <img width="24%" src="docs/images/keyboard.png" alt="Keyboard setup with optional Search focus">
  <img width="24%" src="docs/images/appearance.png" alt="Dark theme with a Pixel drawer bar and Lens">
  <img width="24%" src="docs/images/widget.png" alt="Light theme with system colors, voice search and Lens">
</p>

*Design previews from the app’s resources. Colors and spacing vary by device.*

## Features

- Open your native drawer from Home. Optional **Search focus** brings up the keyboard on compatible Pixels.
- Choose Pixel drawer, Pixel Home or Classic. Adjust the icon, system colors, opacity and margins separately for each widget.
- Add Google Lens or voice search if available. Leave either shortcut off for a simpler bar.
- Keep searches with your launcher. Drawer Relay has no network permission or separate index of your apps.

## Installation

**[Download a signed APK](https://github.com/Dr-Crow/drawer-relay/releases/latest)** · Android 12 or newer · Designed for Pixel Launcher

1. Open the APK from the release assets. Coming from the 0.7.0 preview? Read the [migration steps](docs/INSTALL.md#moving-from-a-test-build) before uninstalling.
2. Open **Drawer Relay** and follow **Setup guide**. Search focus is optional. The floating shortcut can stay off.
3. Tap **Add widget** and confirm. From Home, tap the middle of the bar and type *Calculator* to check for a local app result.

See [installation and troubleshooting](docs/INSTALL.md) for updates, resizing and shortcut tests.

## Can it replace the bottom Google bar?

**Experimental.** Adding a widget leaves the fixed Google bar in place. The packaged widget meets the open-source Launcher3 selection checks. Pixel Launcher decides whether to display it in the dock.

The [fixed-bar guide](Pixel-bottom-bar.md) covers the system picker, an optional ADB test and how to restore your previous provider. A successful test means the **bottom bar itself** opens the native drawer with the keyboard ready after the extra widget is gone.

## Development

Java and Android XML · Minimum API 31 · Target API 36 · JDK 21 · Build Tools 36.0.0

```bash
bash ci/build.sh check
```

The [developer guide](docs/DEVELOPMENT.md) covers prerequisites, tests and project structure. [CircleCI](https://app.circleci.com/pipelines/github/Dr-Crow/drawer-relay) checks pushes to every branch in this repository. Pull request events, forks and tags do not run these checks. The [release guide](RELEASE.md) explains how Conventional Commits drive semantic-release. On eligible pushes to main, CircleCI builds, signs and independently verifies the APK before publishing it to GitHub Releases.

## Project status

Independent project. No open-source license has been selected. Google, Pixel and Lens are trademarks of Google LLC. Drawer Relay is unaffiliated with Google.
