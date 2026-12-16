package local.drawerrelay;

/** Plan only from actions the launcher advertises to ordinary apps. */
enum Route {
    FOCUSED, DRAWER, UNAVAILABLE;

    static Route choose(boolean focusAvailable, boolean drawerAvailable, boolean preferDrawer) {
        if (focusAvailable && (!preferDrawer || !drawerAvailable)) return FOCUSED;
        if (drawerAvailable) return DRAWER;
        return UNAVAILABLE;
    }
}
