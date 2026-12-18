# Privacy and access

[Overview](../README.md) · [Setup](INSTALL.md)

Drawer Relay opens another app’s search interface. It has no Internet, recording, camera or contacts permission. It stores setup progress, appearance, shortcut choices and widget preferences locally. It keeps no query history, analytics or separate index of installed apps.

## Optional Search focus

Android treats Accessibility as sensitive because it can allow system actions. On a compatible Pixel, this service requests **All Apps** after a widget tap when the device is unlocked. It subscribes to no accessibility events. Screen content retrieval, screenshots, gesture injection and key filtering are disabled. You can turn it off in Android Accessibility settings and still use the ordinary drawer action where supported.

## Who handles results?

Pixel Launcher decides what to show, including whether an unlocked Private Space app appears. Drawer Relay cannot unlock a profile. The selected launcher or search provider may offer online results. For the direct Lens shortcut, a private Drawer Relay activity starts Lens for a result so Google can identify the caller. Drawer Relay discards any returned data. Google and Lens handle their own microphone, camera, network requests and data policies when you use those shortcuts.

When reporting a problem, describe the behavior. Omit app names from private profiles, personal queries, device identifiers, account details and unredacted screenshots.
