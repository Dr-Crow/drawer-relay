package local.drawerrelay;

import android.content.Context;
import android.content.SharedPreferences;

/** Id 0 is the shared baseline. Only an explicit customization detaches a widget. */
final class Profiles {
    interface Editor { int profileId(); }
    static int current(Context c) { return c instanceof Editor ? ((Editor)c).profileId() : 0; }
    private static SharedPreferences store(Context c, int id) {
        return c.getSharedPreferences(id > 0 ? "widget_" + id : "route", Context.MODE_PRIVATE);
    }
    static boolean custom(Context c, int id) {
        return id > 0 && store(c, id).getBoolean("custom", false);
    }
    static SharedPreferences read(Context c, int id) {
        return store(c, custom(c,id) ? id : 0);
    }
    static void detach(Context c, int id) {
        if (id <= 0 || custom(c,id)) return;
        SharedPreferences p = store(c,0);
        SharedPreferences.Editor out = store(c,id).edit().clear();
        for (String key : new String[]{"appearance","lead","shortcut","lastShortcut","voiceMode","opacity"}) {
            if (p.contains(key)) out.putInt(key,p.getInt(key,0));
        }
        for (String key : new String[]{"pixelStyle","mic","lensConfirmed","fullWidth","sharedSpacing","dynamic"}) {
            if (p.contains(key)) out.putBoolean(key,p.getBoolean(key,false));
        }
        out.putBoolean("custom",true).apply();
    }
    static void reset(Context c, int id) {
        store(c,id).edit().clear().apply();
    }
}
