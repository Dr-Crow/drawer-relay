# Try the fixed bottom bar

[Overview](README.md) · [Install the widget first](docs/INSTALL.md) · [Rollback](#rollback)

**Experimental on Pixel Launcher.** The goal is to tap the persistent search bar below the dock and start typing in the same drawer you get by swiping up. A separate widget above the dock only checks that the shortcut works.

## Choose a method

1. Verify the ordinary widget opens the drawer and focus works. Keep Pixel Launcher as Home. Choose a distinctive left icon such as **Magnifier** under **Shared settings** so you can tell if the bottom bar changes.
2. If present, check **Settings → Apps → Default apps → Default search engine app**. If Drawer Relay appears, note the current provider, select Drawer Relay, then go to [Verify the result](#verify-the-result). To undo, select the previous provider in the same menu.
3. If you see only Google, the app cannot add itself to that list. The ADB experiment below may be ignored. You can leave the original setting untouched and keep using the regular widget.

[Google’s guidance](https://www.android.com/choicescreen/search-widget-guidance/) covers eligible providers in the EEA, UK, Japan and India from Android 17 QPR2. It makes no promise of US availability. The default browser is a separate setting.

## Optional ADB experiment

This writes a preferred package name for Android user 0. It does not grant permissions, force an app into the picker, or control keyboard focus. On builds that honor it, the launcher can host the selected app’s search widget. [Some users report no change](https://www.reddit.com/r/MadebySameerasw/comments/1wydlqw/replace_pixel_launcher_searchbar_doesnt_work_on/) on later betas.

Use [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools) on a trusted, already authorized computer with only the intended Pixel connected. Read [Rollback](#rollback) first. Run commands one at a time.

```bash
adb shell am get-current-user
adb shell pm path --user 0 local.drawerrelay
adb shell settings --user 0 get secure selected_search_engine
```

**Save the last output exactly.** Stop if the user is not 0, no APK path appears, a command fails, policy restricts changes, or the original value is anything other than a package name or `null`. If the value is already `local.drawerrelay`, skip the write and locate your saved original value before any rollback.

```bash
adb shell settings --user 0 put secure selected_search_engine local.drawerrelay
adb shell settings --user 0 get secure selected_search_engine
```

If the value is still the original, stop. If it says `local.drawerrelay`, look at Home. If necessary, restart Pixel Launcher once with the following command and press Home. The screen may briefly disappear. Never clear launcher data.

```bash
adb shell am force-stop --user 0 com.google.android.apps.nexuslauncher
```

## Verify the result

- Confirm your distinctive icon is visible in the **fixed bar below the dock**. If Google remains or the slot is blank, roll back.
- Remove just the temporary widget using **Remove**. Tap the **fixed bar**. With Search focus on, type *Calculator* immediately and confirm you get a local app result in the native drawer.
- Compare with the swipe-up drawer. If you use Private Space, verify the same visibility when unlocked and locked. Check again after a normal phone restart.

If the launcher ignores the change, the keyboard never appears, or the result does not persist, restore the original provider. A setting value alone cannot establish success.

## Rollback

If you used the Settings picker, select the previous provider there. For ADB, read the current value before changing anything.

```bash
adb shell settings --user 0 get secure selected_search_engine
```

If already restored, skip the write. If it names a different provider from both your saved value and Drawer Relay, stop to avoid overwriting a later change. Only if it still says `local.drawerrelay`, choose **one** of these paths using your saved value.

**Originally `null`** — remove the override.

```bash
adb shell settings --user 0 delete secure selected_search_engine
```

**Originally a package** — replace `ORIGINAL_PACKAGE` below with that exact package name.

```bash
adb shell settings --user 0 put secure selected_search_engine ORIGINAL_PACKAGE
```

Read the setting again. Restart the launcher once if needed, then press Home. Verify the old bar is back before uninstalling Drawer Relay.

## Why this may work

[Launcher3’s search widget lookup](https://android.googlesource.com/platform/packages/apps/Launcher3/+/master/src/com/android/launcher3/qsb/QsbContainerView.java#97) looks at the selected package, skips providers with a configuration activity and prefers a searchbox widget. Drawer Relay 0.7.0 ships one such provider with `home_screen|searchbox` and a default layout. Pixel Launcher can differ from Launcher3, and widget binding is a separate step.
