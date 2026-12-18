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
3. For a regular widget, tap **Add widget** and confirm. For the fixed dock, use the Android 17 instructions below. From Home, tap the middle of the bar and type *Calculator* to check for a local app result.

For Lens that closes or a silent mic, open **Shortcut help**. Test the affected icon, choose **Try another way** if offered, then **Keep this shortcut** when it works. See [installation and troubleshooting](docs/INSTALL.md).

## Use the fixed bottom bar on Android 17

**Optional, build-dependent.** A Pixel 10 Pro XL owner confirmed that tapping below the dock opened Pixel Launcher’s drawer with the keyboard ready on Android 17 QPR2 (`CP4A.261205.008.B3`, Drawer Relay 0.7.2, Search focus on). Reboot persistence and other builds remain unverified. A regular widget needs no ADB.

Check **Settings → Apps → Default apps → Default search engine app** first. If Drawer Relay is listed, select it there and skip ADB. Otherwise the [fixed-bar guide](Pixel-bottom-bar.md) describes an unofficial change to Android’s saved setup choice and default search provider. You can also open **Fixed bottom bar** in step 3 of the setup guide or under **Setup and help**. Keep Pixel Launcher as Home. Use [Platform Tools](https://developer.android.com/tools/releases/platform-tools) on a trusted computer with USB debugging authorized. Run one line at a time.

### Save your settings

```sh
adb devices
adb shell am get-current-user
adb shell pm path --user 0 local.drawerrelay
adb shell settings --user 0 get secure search_engine_role_available
adb shell cmd role get-role-holders --user 0 android.app.role.SEARCH_ENGINE
adb shell settings --user 0 get secure user_setup_search_engine
adb shell settings --user 0 get secure selected_search_engine
```

Continue only with one authorized Pixel, owner user `0`, an installed APK path, role availability `1` and current holder `com.google.android.googlequicksearchbox`. **Save the last two results separately** (setup, then selected). Each must be a package name or `null`. They can differ from the role holder. If Drawer Relay already holds the role, skip setup and keep your earlier backup.

### Switch to Drawer Relay

```sh
adb shell settings --user 0 put secure user_setup_search_engine local.drawerrelay
adb shell settings --user 0 put secure selected_search_engine local.drawerrelay
adb shell cmd role add-role-holder --user 0 android.app.role.SEARCH_ENGINE local.drawerrelay
adb shell cmd role get-role-holders --user 0 android.app.role.SEARCH_ENGINE
```

Expect `local.drawerrelay`. Tap the **fixed bar below the dock** and type *Calculator*. Check for a local app result. Only remove the extra widget after this works. On error, a blank bar or Google still opening, restore the saved values below.

### Switch back to Google

In **Default search engine app**, choose **Google**. If you used only the picker, you are done. For an ADB setup, restore both saved preferences before uninstalling. Check the current values first and stop if another app has taken over.

**Choose one command per key.** For a saved package name, substitute it for the corresponding placeholder. Never paste a placeholder literally.

```sh
adb shell settings --user 0 put secure user_setup_search_engine ORIGINAL_SETUP
adb shell settings --user 0 put secure selected_search_engine ORIGINAL_SELECTED
```

For a saved `null`, use only the matching delete line **instead** of its put line.

```sh
adb shell settings --user 0 delete secure user_setup_search_engine
adb shell settings --user 0 delete secure selected_search_engine
```

If needed, request Google again with the first line. Verify with the second.

```sh
adb shell cmd role add-role-holder --user 0 android.app.role.SEARCH_ENGINE com.google.android.googlequicksearchbox
adb shell cmd role get-role-holders --user 0 android.app.role.SEARCH_ENGINE
```

Check for `com.google.android.googlequicksearchbox` and tap the bottom bar to verify Google opens. Turn off USB debugging when done.

## Development

Java and Android XML · Minimum API 31 · Target API 36 · JDK 21 · Build Tools 36.0.0

```bash
bash ci/build.sh check
```

The [developer guide](docs/DEVELOPMENT.md) covers prerequisites, tests and project structure. [CircleCI](https://app.circleci.com/pipelines/github/Dr-Crow/drawer-relay) checks pushes to every branch in this repository. Pull request events, forks and tags do not run these checks. The [release guide](RELEASE.md) explains how Conventional Commits drive semantic-release. On eligible pushes to main, CircleCI builds, signs and independently verifies the APK before publishing it to GitHub Releases.

## Project status

Independent project. No open-source license has been selected. Google, Pixel and Lens are trademarks of Google LLC. Drawer Relay is unaffiliated with Google.
