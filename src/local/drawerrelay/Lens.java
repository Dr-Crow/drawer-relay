package local.drawerrelay;

import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ActivityInfo;
import android.content.pm.PackageManager;
import android.net.Uri;

/** A separate user tap can open Lens. Never transmit an image, query or account. */
final class Lens {
    private static final String STANDALONE = "com.google.ar.lens";
    private static final String GOOGLE = "com.google.android.googlequicksearchbox";

    static final int HIDDEN = 0, ICON = 1, LINK = 2, DEEP_LINK = 3, GOOGLE_APP = 4;

    static final int CLASSIC_VOICE = 1, WEB_VOICE = 2;

    static Intent find(Context c, int mode) {
        switch (mode) {
            case ICON:
            case GOOGLE_APP:
                Intent icon = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
                return resolve(c, icon, mode == ICON ? STANDALONE : GOOGLE, 0);
            case LINK:
            case DEEP_LINK:
                String link = mode == LINK ? "google://lens" : "googleapp://lens";
                return resolve(c, new Intent(Intent.ACTION_VIEW, Uri.parse(link)), GOOGLE,
                        PackageManager.MATCH_DEFAULT_ONLY);
            default:
                return null;
        }
    }

    // A successful intent lookup cannot tell us what UI Google will show.
    // Prefer the last choice. Never present the ordinary Google app as Lens.
    static int suggest(Context c, int preferred, int tried) {
        for (int option : new int[]{preferred, DEEP_LINK, LINK, ICON}) {
            if (option != LINK && option != ICON && option != DEEP_LINK) continue;
            if ((tried & (1 << option)) == 0 && find(c, option) != null) return option;
        }
        return HIDDEN;
    }

    // 0.7.2 recorded the same value for an automatic choice and a confirmed
    // route. Prefer the deep link on upgrade unless the user pins the old route again.
    static int effective(Context c, SharedPreferences p, int mode) {
        if (mode == HIDDEN || mode == GOOGLE_APP) return mode;
        if (mode == LINK && !p.getBoolean("lensConfirmed", false)) mode = DEEP_LINK;
        return suggest(c, mode, 0);
    }

    static int remembered(Context c) {
        SharedPreferences p = Bar.prefs(c);
        int last = p.getInt("lastShortcut", HIDDEN);
        return last == HIDDEN || last == GOOGLE_APP ? suggest(c, HIDDEN, 0) : effective(c, p, last);
    }

    static Intent voice(Context c) {
        return voice(c, Bar.prefs(c));
    }

    static Intent voice(Context c, SharedPreferences p) {
        int first = p.getInt("voiceMode", CLASSIC_VOICE);
        Intent target = voiceRoute(c, first);
        return target != null ? target : voiceRoute(c, alternate(first));
    }

    static int alternate(int mode) {
        return mode == CLASSIC_VOICE ? WEB_VOICE : CLASSIC_VOICE;
    }

    static Intent voiceRoute(Context c, int mode) {
        if (mode == CLASSIC_VOICE) {
            // Google advertises this filter for search widgets. The generic
            // speech action can instead resolve to the hands-free assistant.
            Intent i = new Intent(GOOGLE + ".action.CLASSIC_GSA_VOICE_SEARCH")
                    .addCategory(GOOGLE + ".category.SEARCH_WIDGET");
            return resolve(c, i, GOOGLE, PackageManager.MATCH_DEFAULT_ONLY);
        }
        if (mode != WEB_VOICE) return null;
        Intent i = new Intent(android.speech.RecognizerIntent.ACTION_WEB_SEARCH)
                .putExtra(android.speech.RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                        android.speech.RecognizerIntent.LANGUAGE_MODEL_WEB_SEARCH)
                .putExtra(android.speech.RecognizerIntent.EXTRA_WEB_SEARCH_ONLY, true);
        return resolve(c, i, GOOGLE, PackageManager.MATCH_DEFAULT_ONLY);
    }

    private static Intent resolve(Context c, Intent intent, String pkg, int flags) {
        try {
            intent.setPackage(pkg);
            ActivityInfo a = intent.resolveActivityInfo(c.getPackageManager(), flags);
            if (a != null && a.exported && a.enabled && pkg.equals(a.packageName)
                    && (a.permission == null || c.checkSelfPermission(a.permission)
                        == PackageManager.PERMISSION_GRANTED)) {
                return intent.setComponent(new ComponentName(pkg, a.name))
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            }
        } catch (SecurityException ignored) {
            // Unsupported. Leave this action out.
        }
        return null;
    }

    static int selected(Context c) {
        return Bar.prefs(c).getInt("shortcut", HIDDEN);
    }

    static void select(Context c, int value) {
        android.content.SharedPreferences.Editor e = Bar.prefs(c).edit();
        if (value != HIDDEN) e.putInt("lastShortcut", value);
        else if (selected(c) != HIDDEN) e.putInt("lastShortcut", selected(c));
        e.putInt("shortcut", value).apply();
    }
}