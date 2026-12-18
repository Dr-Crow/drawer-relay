package local.drawerrelay;

import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;

/** One model for both the preview and the real RemoteViews. */
final class Bar {
    static final int COLOR = 0, SEARCH = 1, NONE = 2;
    static final int DRAWER = 0, HOME = 1, CLASSIC = 2;
    final int lead, mode, style, opacity, backdrop;
    final boolean dynamic;
    final Intent lens, mic;
    final boolean caption;
    final int icon, lensIcon, layout;
    final boolean pixelStyle, fullWidth;

    int inset(float density) {
        return insetFor(style, fullWidth, density);
    }

    static int insetFor(int style, boolean fullWidth, float density) {
        return !fullWidth ? Math.round(8 * density) : 0;
    }

    static int layoutFor(int style) {
        return style == DRAWER ? R.layout.bar_drawer : style == HOME ? R.layout.bar_pixel : R.layout.bar;
    }

    static SharedPreferences prefs(Context c) {
        return Profiles.read(c, Profiles.current(c));
    }

    Bar(Context c, boolean active) { this(c, active, Profiles.current(c)); }

    Bar(Context c, boolean active, int widgetId) {
        SharedPreferences p = Profiles.read(c, widgetId);
        opacity = Math.min(100, Math.max(20, p.getInt("opacity",100)));
        dynamic = p.getBoolean("dynamic", false);
        lead = p.getInt("lead", COLOR);
        mode = Lens.effective(c, p, p.getInt("shortcut", Lens.HIDDEN));
        lens = active ? Lens.find(c, mode) : null;
        mic = active && p.getBoolean("mic", false) ? Lens.voice(c, p) : null;
        caption = lead == NONE && lens == null && mic == null;
        style = p.getInt("appearance", p.getBoolean("pixelStyle", true) ? DRAWER : CLASSIC);
        pixelStyle = style != CLASSIC;
        // Preserve the visible width of a pre-0.6 Classic bar on first upgrade.
        if (!p.getBoolean("sharedSpacing", false)) {
            p.edit().putBoolean("fullWidth", style == CLASSIC || p.getBoolean("fullWidth", false))
                    .putBoolean("sharedSpacing", true).apply();
        }
        fullWidth = p.getBoolean("fullWidth", false);
        layout = layoutFor(style);
        backdrop = dynamic ? R.drawable.system_pill : style == DRAWER ? R.drawable.drawer_pill :
                style == HOME ? R.drawable.pixel_pill : R.drawable.pill;
        icon = iconFor(lead);
        lensIcon = mode == Lens.GOOGLE_APP ? iconFor(SEARCH) : style == DRAWER ? R.drawable.drawer_lens :
                (pixelStyle ? R.drawable.tonal_lens : R.drawable.lens);
    }

    int iconFor(int value) {
        if (value == NONE) return R.drawable.hidden;
        if (value == COLOR) return pixelStyle ? R.drawable.gradient_g : R.drawable.g;
        if (style == DRAWER) return R.drawable.drawer_search;
        return pixelStyle ? R.drawable.tonal_search : R.drawable.search;
    }
}
