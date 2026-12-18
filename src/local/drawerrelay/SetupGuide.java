package local.drawerrelay;

import android.app.Dialog;
import android.view.View;
import android.widget.TextView;
import android.widget.ProgressBar;

final class SetupGuide {
    private final MainActivity owner;
    private Dialog dialog;
    int step = -1;

    SetupGuide(MainActivity owner) { this.owner = owner; }

    void open(int index) {
        if (dialog == null) {
            dialog = new Dialog(owner, R.style.AppTheme);
            dialog.setContentView(R.layout.guide);
            owner.insets(dialog.findViewById(R.id.guideRoot));
            dialog.setOnCancelListener(d -> complete());
            dialog.findViewById(R.id.skip).setOnClickListener(v -> complete());
            dialog.findViewById(R.id.previous).setOnClickListener(v -> open(step - 1));
            dialog.show();
            dialog.getWindow().setLayout(-1,-1);
        }
        step = Math.max(0,Math.min(2,index));
        refresh();
        ((android.widget.ScrollView)dialog.findViewById(R.id.guideRoot)).scrollTo(0,0);
    }

    void close() {
        if (dialog != null) dialog.dismiss();
        dialog = null;
        step = -1;
    }

    private void complete() {
        owner.getSharedPreferences("guide",0).edit().putBoolean("done", true).apply();
        close();
    }

    private void label(int id, int string) {
        ((TextView)dialog.findViewById(id)).setText(string);
    }
    private void button(int id, int string, Runnable action) {
        label(id,string);
        dialog.findViewById(id).setOnClickListener(v -> action.run());
    }

    void refresh() {
        if (dialog == null) return;
        Pixel pixel = new Pixel(owner);
        boolean ready = pixel.ready();
        boolean supported = pixel.supported();
        boolean placed = owner.widgets().length > 0;
        int status = !supported ? R.string.unavailable : pixel.isPixel ? R.string.pixel_ok : R.string.other_ok;
        ((ProgressBar)dialog.findViewById(R.id.progress)).setProgress(step+1);
        ((TextView)dialog.findViewById(R.id.stage)).setText(owner.getString(R.string.step,step+1));
        ((android.widget.ImageView)dialog.findViewById(R.id.art)).setImageResource(
                new int[]{R.drawable.guide_apps,R.drawable.guide_keys,R.drawable.guide_place}[step]);
        View previous = dialog.findViewById(R.id.previous);
        previous.setVisibility(step == 0 ? View.GONE : View.VISIBLE);
        View secondary = dialog.findViewById(R.id.secondary);
        secondary.setVisibility(View.GONE);
        View dock = dialog.findViewById(R.id.dockGuide);
        dock.setVisibility(step == 2 && pixel.isPixel ? View.VISIBLE : View.GONE);
        dock.setOnClickListener(v -> owner.dockGuide());
        if (step == 0) {
            label(R.id.guideTitle,R.string.welcome);
            label(R.id.guideBody,R.string.welcome_desc);
            label(R.id.guideStatus,status);
            label(R.id.guideNote,supported ? R.string.normal_note : R.string.no_launcher);
            if (supported || pixel.isPixel) button(R.id.primary,R.string.next,() -> open(1));
            else button(R.id.primary,R.string.open_home,owner::homeSettings);
        } else if (step == 1) {
            label(R.id.guideTitle,R.string.typing);
            label(R.id.guideBody,!pixel.isPixel ? R.string.other_tip : ready ? R.string.active : R.string.typing_desc);
            label(R.id.guideStatus,ready ? R.string.ready : !pixel.isPixel ? status :
                    FocusService.connected() ? R.string.missing : R.string.focus_off);
            label(R.id.guideNote,pixel.isPixel ? R.string.typing_note : R.string.normal_note);
            if (ready || !pixel.isPixel) button(R.id.primary,R.string.next,() -> open(2));
            else {
                button(R.id.primary,R.string.access,() -> owner.findViewById(R.id.access).performClick());
                secondary.setVisibility(View.VISIBLE);
                button(R.id.secondary,R.string.later,() -> open(2));
            }
        } else {
            label(R.id.guideTitle,!supported ? R.string.drawer_label : placed ? R.string.placed_title : R.string.placement);
            label(R.id.guideBody,!supported ? R.string.no_launcher : placed ? R.string.placed_desc : R.string.placement_desc);
            label(R.id.guideStatus,placed ? R.string.placed : status);
            label(R.id.guideNote,!supported ? R.string.check_note : placed ? R.string.test_note : R.string.manual_pin);
            if (placed || !supported) button(R.id.primary,R.string.finish,this::complete);
            else {
                button(R.id.primary,R.string.pin,() -> {
                    complete();
                    owner.findViewById(R.id.pin).performClick();
                });
                secondary.setVisibility(View.VISIBLE);
                button(R.id.secondary,R.string.add_later,this::complete);
            }
        }
    }
}