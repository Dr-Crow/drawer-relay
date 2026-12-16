package local.drawerrelay;

import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ActivityInfo;
import android.content.pm.PackageManager;
import android.content.SharedPreferences;

final class Pixel {
    private static final String PIXEL = "com.google.android.apps.nexuslauncher";
    // Launcher3 implementation detail. Never assume the installed launcher exposes it.
    private static final String TOGGLE = "launcher.intent_action_all_apps_toggle";
    private final Intent focused;
    private final Intent drawer;

    final String home;
    final boolean isPixel;

    Pixel(Context context) {
        String name = null;
        try {
            ActivityInfo resolved = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME)
                    .resolveActivityInfo(context.getPackageManager(), PackageManager.MATCH_DEFAULT_ONLY);
            if (resolved != null && !"android".equals(resolved.packageName)) name = resolved.packageName;
        } catch (SecurityException ignored) { }
        home = name;
        isPixel = PIXEL.equals(name);
        focused = isPixel ? resolve(context, TOGGLE, name) : null;
        drawer = name == null ? null : resolve(context, Intent.ACTION_ALL_APPS, name);
    }

    boolean ready() { return isPixel && FocusService.available(); }
    boolean supported() { return ready() || drawer != null || focused != null; }

    private static Intent resolve(Context context, String action, String pkg) {
        for (boolean home : new boolean[]{ true, false }) {
            Intent target = new Intent(action).setPackage(pkg)
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            if (home) target.addCategory(Intent.CATEGORY_HOME);
            ActivityInfo a;
            try {
                a = target.resolveActivityInfo(context.getPackageManager(), PackageManager.MATCH_DEFAULT_ONLY);
            } catch (SecurityException declined) {
                continue;
            }
            if (a != null && a.exported && a.enabled && pkg.equals(a.packageName)
                    && (a.permission == null || context.checkSelfPermission(a.permission)
                        == PackageManager.PERMISSION_GRANTED)) {
                return target.setComponent(new ComponentName(a.packageName, a.name));
            }
        }
        return null;
    }

    boolean both() { return focused != null && drawer != null; }

    Route route(boolean preferDrawer) {
        return Route.choose(focused != null, drawer != null, preferDrawer);
    }

    Intent intent(boolean preferDrawer) {
        switch (route(preferDrawer)) {
            case FOCUSED: return new Intent(focused);
            case DRAWER: return new Intent(drawer);
            default: return null;
        }
    }

    private static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("route", Context.MODE_PRIVATE);
    }

    static boolean preferDrawer(Context c) {
        return prefs(c).getBoolean("plain", false);
    }

    static void setPreferDrawer(Context c, boolean value) {
        prefs(c).edit().putBoolean("plain", value).apply();
    }
}
