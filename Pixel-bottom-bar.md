# Fixed bottom bar

[Overview](README.md) · [Install](docs/INSTALL.md) · [Switch back to Google](#rollback)

## Before you start

The fixed search bar sits **below the row of favorite apps**. A widget you drag onto Home is separate. Selecting a default provider can affect other system search surfaces. The browser default is independent.

Keep Pixel Launcher as Home. Open Drawer Relay and test a regular widget if you have one. For immediate typing, enable **Search focus** if you want it. Leave the floating shortcut off. Use **Setup and help → Fixed bottom bar** for the in-app instructions in versions that include them.

Try **Settings → Apps → Default apps → Default search engine app** first. Record your current choice. If Drawer Relay appears, select it there and [verify the result](#verify-the-result).

## Android 17 QPR2

The [complete commands and backup steps](README.md#use-the-fixed-bottom-bar-on-android-17) are for a single owner profile with Google currently holding the search role. Install Android Platform Tools on a trusted computer. Unlock your Pixel, turn on USB debugging in Developer options, connect a data cable, and allow that computer on the phone. Stop if authorization fails, a policy blocks changes or a prerequisite differs. Leave the regular widget in place while testing.

The ADB method replaces the provider package recorded during setup and the older selected-provider preference, then requests the normal search role. This is an unofficial configuration. An OS update may change or undo it. It does not require root, an app grant to write secure settings or changing role availability. The older single preference command left Google in the dock on the tested build.

## Verify the result

1. The role check should return `local.drawerrelay`. This alone cannot prove what the launcher displays.
2. Tap below the dock. With Search focus on, type *Calculator* immediately and confirm that an installed app appears. Compare with an ordinary swipe up. Only the launcher controls unlocked Private Space results.
3. Remove only the extra floating widget if desired. Repeat the tap, then repeat again after your next normal reboot. Record failures separately from Lens or voice issues.
4. If the bar is missing or still opens Google, use the rollback below. Never clear launcher storage.

## Rollback

[Switch back to Google](README.md#switch-back-to-google) before uninstalling. If you used the picker alone, reselect your original provider there. For ADB, restore each saved key separately, including after a partial setup. If you lost the saved values, select Google through Settings and avoid guessing the prior values. Confirm Google opens from the dock. Turn off USB debugging after testing.

## References

[Android’s search role migration](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/android17-qpr2-release/services/core/java/com/android/server/search/SearchManagerService.java#666) and [qualification logic](https://android.googlesource.com/platform/packages/modules/Permission/+/refs/heads/android17-qpr2-release/PermissionController/role-controller/java/com/android/role/controller/behavior/v37r2/SearchEngineRoleBehavior.java#118) explain why the setup choice matters. [Google’s provider guidance](https://www.android.com/choicescreen/search-widget-guidance/) describes the regional picker. [Intelligent Search](https://github.com/Peacetothemountain/Intelligent-Search) provided the lead for testing the setup choice.
