package local.drawerrelay;

import android.app.Activity;
import android.app.AlertDialog;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ArrayAdapter;
import android.widget.CheckedTextView;
import android.widget.FrameLayout;
import android.widget.ImageView;

/** Decorative comparisons. No launcher, microphone or camera actions are bound here. */
final class StyleSamples {
    private final Activity activity;
    private final float density;
    private int lastStyle = -1;
    private boolean lastWidth;

    StyleSamples(Activity activity) {
        this.activity = activity;
        density = activity.getResources().getDisplayMetrics().density;
    }

    private View sample(int style, boolean fullWidth, FrameLayout parent) {
        View bar = activity.getLayoutInflater().inflate(Bar.layoutFor(style), parent, false);
        int inset = Bar.insetFor(style, fullWidth, density);
        bar.setPadding(inset, 0, inset, 0);
        bar.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS);
        for (int id : new int[]{R.id.tap, R.id.mic, R.id.lens}) {
            View part = bar.findViewById(id);
            part.setVisibility(View.VISIBLE);
            part.setClickable(false);
            part.setFocusable(false);
        }
        return bar;
    }

    void bindSummary(ImageView summary, Bar selection) {
        if (lastStyle == selection.style && lastWidth == selection.fullWidth) return;
        // Render the very same XML at a normal size, then fit it into the settings row.
        View v = sample(selection.style, selection.fullWidth, new FrameLayout(activity));
        int w = Math.round(252 * density), h = Math.round(52 * density);
        v.measure(View.MeasureSpec.makeMeasureSpec(w, View.MeasureSpec.EXACTLY),
                View.MeasureSpec.makeMeasureSpec(h, View.MeasureSpec.EXACTLY));
        v.layout(0, 0, w, h);
        Bitmap image = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        v.draw(new Canvas(image));
        summary.setImageBitmap(image);
        lastStyle = selection.style;
        lastWidth = selection.fullWidth;
    }

    void show(Runnable refresh) {
        Bar selection = new Bar(activity, false);
        String[] names = activity.getResources().getStringArray(R.array.looks);
        ArrayAdapter<String> adapter = new ArrayAdapter<String>(activity, R.layout.style_sample,
                R.id.sampleName, names) {
            @Override public int getViewTypeCount() { return names.length; }
            @Override public int getItemViewType(int position) { return position; }

            @Override public View getView(int position, View recycled, ViewGroup parent) {
                View row = super.getView(position, recycled, parent);
                FrameLayout box = row.findViewById(R.id.sampleBox);
                if (box.getChildCount() == 0) {
                    box.addView(sample(position, selection.fullWidth, box));
                    box.setClipToOutline(true);
                }
                CheckedTextView name = row.findViewById(R.id.sampleName);
                name.setChecked(position == selection.style);
                row.setContentDescription(names[position]);
                return row;
            }
        };
        View title = activity.getLayoutInflater().inflate(R.layout.style_title, null);
        new AlertDialog.Builder(activity).setCustomTitle(title)
                .setSingleChoiceItems(adapter, selection.style, (dialog, which) -> {
                    Bar.prefs(activity).edit().putInt("appearance", which).apply();
                    dialog.dismiss();
                    refresh.run();
                }).setNegativeButton(R.string.no, null).show();
    }
}
