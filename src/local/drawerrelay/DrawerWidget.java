package local.drawerrelay;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.view.View;
import android.widget.RemoteViews;

public final class DrawerWidget extends AppWidgetProvider {
    private static final String FOCUS = "local.drawerrelay.action.FOCUS";
    private static final int FLAGS = PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT;

    @Override public void onUpdate(Context c, AppWidgetManager manager, int[] ids) {
        if (ids == null || ids.length == 0) return;
        Pixel pixel = new Pixel(c);
        Intent target = pixel.intent(Pixel.preferDrawer(c));
        boolean focus = pixel.ready();
        for (int id : ids) updateOne(c, manager, id, target, focus);
    }

    private void updateOne(Context c, AppWidgetManager manager, int id, Intent target, boolean focus) {
        Bar bar = new Bar(c, target != null || focus, id);
        RemoteViews views = new RemoteViews(c.getPackageName(), bar.layout);
        int side = bar.inset(c.getResources().getDisplayMetrics().density);
        views.setViewPadding(R.id.frame, side, 0, side, 0);
        views.setImageViewResource(R.id.backdrop, bar.backdrop);
        views.setInt(R.id.backdrop, "setImageAlpha", Math.round(2.55f * bar.opacity));
        int mode = bar.mode;
        Intent lens = bar.lens;
        views.setViewVisibility(R.id.lead, bar.lead == Bar.NONE ? View.GONE : View.VISIBLE);
        views.setImageViewResource(R.id.lead, bar.icon);
        views.setViewVisibility(R.id.mic, bar.mic == null ? View.GONE : View.VISIBLE);
        if (bar.mic != null) {
            views.setOnClickPendingIntent(R.id.mic, PendingIntent.getActivity(c, 20, bar.mic, FLAGS));
        }
        views.setViewVisibility(R.id.lens, lens == null ? View.GONE : View.VISIBLE);
        if (lens != null) {
            views.setOnClickPendingIntent(R.id.lens, PendingIntent.getActivity(c, mode,
                    lens.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), FLAGS));
            views.setImageViewResource(R.id.lens, bar.lensIcon);
            views.setContentDescription(R.id.lens, c.getString(mode == Lens.GOOGLE_APP ?
                    R.string.google_open : R.string.lens_open));
        }
        boolean setup = !focus && target == null;
        if (setup)
            target = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        views.setTextViewText(R.id.hint, setup ? c.getString(R.string.name) : bar.caption ? c.getString(R.string.caption) : "");
        views.setContentDescription(R.id.tap, c.getString(setup ? R.string.setup : R.string.open));
        PendingIntent tap = focus
                ? PendingIntent.getBroadcast(c, 10, new Intent(c, DrawerWidget.class).setAction(FOCUS), FLAGS)
                : PendingIntent.getActivity(c, 0, target, FLAGS);
        views.setOnClickPendingIntent(R.id.tap, tap);
        manager.updateAppWidget(new int[]{id}, views);
    }

    @Override public void onDeleted(Context c, int[] ids) {
        for (int id : ids) if (id > 0) Profiles.reset(c,id);
    }

    static void refresh(Context c) {
        AppWidgetManager m = AppWidgetManager.getInstance(c);
        if (m != null) new DrawerWidget().onUpdate(c, m,
                m.getAppWidgetIds(new ComponentName(c, DrawerWidget.class)));
    }

    @Override public void onReceive(Context c, Intent i) {
        if (FOCUS.equals(i.getAction())) {
            if (!new Pixel(c).isPixel || !FocusService.openFromWidget()) {
                refresh(c);
                android.widget.Toast.makeText(c, R.string.focus_failed, android.widget.Toast.LENGTH_SHORT).show();
            }
        } else if (Intent.ACTION_MY_PACKAGE_REPLACED.equals(i.getAction())) refresh(c);
        else super.onReceive(c, i);
    }
}
