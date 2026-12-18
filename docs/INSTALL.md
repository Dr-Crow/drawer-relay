# Install Drawer Relay

[Overview](../README.md) · [Fixed bottom bar and rollback](../Pixel-bottom-bar.md)

You need Android 12 or later. Pixel Launcher is the primary target. The regular widget works without ADB, root or a change of default search engine.

## 1. Install or update

Use an APK from [GitHub Releases](https://github.com/Dr-Crow/drawer-relay/releases) or [build your own](DEVELOPMENT.md). See the [signing certificate and checksum instructions](../RELEASE.md#android-signing). The source ZIP is for developers. It cannot be installed as an Android app.

1. Open the APK in Files. Review the Android installation prompt. If you allow this source to install apps, revoke that access afterwards.
2. For an update, choose **Update**. Android requires a matching signing identity. If it rejects the update, keep your installed copy and verify the source and signer. Builds from a different machine usually have a different test key.
3. Open **Drawer Relay**. Returning users can replay the wizard from **Setup and help → Setup guide**.

### Moving from a test build

The settings footer shows **Test build** or **Release** on new builds. This label helps identify the build type. Verify the signing certificate to confirm authenticity. The test-signed 0.7.0 preview cannot update directly to a production build. If you changed the fixed search provider, [restore it first](../Pixel-bottom-bar.md). Save your settings and widget placement. Uninstalling removes local app data. Install the signed release, run setup again and add the widget back. Future updates signed with the same production key can install in place.

## 2. Choose how the keyboard opens

Try the normal widget first. If one tap opens the drawer but leaves the keyboard hidden, tap the drawer search field or try **Search focus**.

In **Drawer Relay → Keyboard**, tap **Open Accessibility**. Find **Drawer Relay • Search focus**, read the disclosure and enable the service only if you want this behavior. Leave its separate floating shortcut off. If Android restricts access, leave the service off and tap the search field manually. [What the service does](PRIVACY.md)

## 3. Place and test the bar

Choose **Add widget**. If the system doesn’t offer placement, hold an empty area on Home, open **Widgets**, then find **Drawer Relay**. Hold the placed widget and drag the handles to resize it.

- **Five columns** is the requested starting size. Your launcher assigns the actual space.
- **Side margins** adds 8 dp at either end inside that space. All three styles share this setting. Classic is 48 dp tall, the two Pixel styles are 52 dp.
- **Choose a widget** copies shared settings to a particular widget when selected. **Use shared settings** links it back. Keyboard access applies to every widget.

Tap the center from Home and search for an installed app. Compare with swiping up into the drawer. If you use Private Space, compare the same app with the space unlocked and locked. Your launcher controls which results appear.

**Want only the fixed bar?** Follow the [fixed-bar guide](../Pixel-bottom-bar.md) or choose **Fixed bottom bar** in step 3 of the setup guide. If you also placed a regular widget, keep it until you verify the dock.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Tapping the bar opens settings | Open **Setup and help → Check compatibility**. Confirm the Home app offers a supported drawer action. |
| The keyboard stays closed | Check **Keyboard**. If Search focus is unavailable, tap the search field in the drawer. |
| Lens flashes and closes | After updating, open Drawer Relay once to refresh the bar. Try **Shortcut help → Test Google Lens**. If it closes, choose **Try another way**. Keep only the shortcut that opens and stays open. If none work, open Lens once from the Pixel drawer, complete any prompts from Google and retry. A first-time Lens test is optional and may open the camera. |
| Mic does nothing | Choose **Shortcut help → Test voice search**. Try another way if offered. Keep the shortcut that shows “Listening…”. If neither works, check Google’s microphone permission and the system microphone toggle. |
| Google says “Listening…” | Say a short query and check for a result. The screen confirms the handoff. Google handles recording and search. |
| A shortcut is grayed out | Check if the corresponding Google app is installed and enabled. Test its own shortcut in the drawer. |
| Bar looks too faint | Increase **Background opacity** or disable **Match system colors**. |

## Remove

If you changed the bottom bar, [restore the old provider](../Pixel-bottom-bar.md#rollback) **before uninstalling**. Turn off Search focus if enabled. Hold the extra widget and select **Remove**. Uninstall Drawer Relay if desired.
