package local.drawerrelay;

import android.app.Activity;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Insets;
import android.os.Bundle;
import android.provider.Settings;
import android.view.View;
import android.view.WindowInsets;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;

public final class MainActivity extends Activity implements Profiles.Editor {
    private SetupGuide setup;
    private int editId, openStep = -1;
    private android.widget.SeekBar opacity;
    private Switch dynamic;
    @Override public int profileId() { return editId; }
    int[] widgets() {
        AppWidgetManager m = AppWidgetManager.getInstance(this);
        int[] ids = m == null ? null : m.getAppWidgetIds(new ComponentName(this, DrawerWidget.class));
        if (ids == null) return new int[0];
        java.util.Arrays.sort(ids);
        return ids;
    }

    void insets(View root) {
        root.setOnApplyWindowInsetsListener((v, insets) -> {
            Insets padding = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
            v.setPadding(padding.left, padding.top, padding.right, padding.bottom);
            return insets;
        });
    }
    void homeSettings() {
        try { startActivity(new Intent(Settings.ACTION_HOME_SETTINGS)); }
        catch (ActivityNotFoundException | SecurityException e) {
            Toast.makeText(this,R.string.no_launcher,Toast.LENGTH_LONG).show();
        }
    }

    private void info(int title, String body) {
        new android.app.AlertDialog.Builder(this).setTitle(title).setMessage(body)
                .setPositiveButton(R.string.close,null).show();
    }

    void dockGuide() {
        View guide = getLayoutInflater().inflate(R.layout.dock_guide, null);
        android.app.role.RoleManager roles = getSystemService(android.app.role.RoleManager.class);
        String role = "android.app.role.SEARCH_ENGINE";
        boolean available = roles != null && roles.isRoleAvailable(role);
        boolean selected = available && roles.isRoleHeld(role);
        if (selected || !available || !new Pixel(this).isPixel) {
            ((TextView)guide.findViewById(R.id.dockIntro)).setText(
                    selected ? R.string.dock_status : R.string.dock_unavailable);
            guide.findViewById(R.id.dockSetup).setVisibility(View.GONE);
            if (!selected) guide.findViewById(R.id.dockVerify).setVisibility(View.GONE);
        }
        new android.app.AlertDialog.Builder(this)
                .setTitle(R.string.bottom).setView(guide)
                .setPositiveButton(R.string.close, null)
                .setNeutralButton(R.string.default_apps, (d, i) -> {
                    try {
                        startActivity(new Intent(Settings.ACTION_MANAGE_DEFAULT_APPS_SETTINGS));
                    } catch (ActivityNotFoundException | SecurityException ignored) {
                        Toast.makeText(this, R.string.dock_intro, Toast.LENGTH_LONG).show();
                    }
                }).show();
    }

    private void check() {
        Pixel p = new Pixel(this);
        boolean lens = Lens.suggest(this,Lens.selected(this),0) != Lens.HIDDEN;
        String report = getString(R.string.home_label)+"  ·  "+(p.home == null ? "—" : p.home)
                +"\n\n"+getString(R.string.drawer_label)+"  ·  "+getString(p.supported()?R.string.present:R.string.absent)
                +"\n"+getString(R.string.focus_label)+"  ·  "+getString(p.ready()?R.string.on:
                    !p.isPixel || FocusService.connected()?R.string.absent:R.string.off)
                +"\n"+getString(R.string.lens)+"  ·  "+getString(lens?R.string.present:R.string.absent)
                +"\n"+getString(R.string.voice)+"  ·  "+getString(Lens.voice(this)!=null?R.string.present:R.string.absent)
                +"\n\n"+ getString(!p.supported()?R.string.no_launcher:R.string.check_note);
        android.app.AlertDialog.Builder d = new android.app.AlertDialog.Builder(this)
                .setTitle(R.string.diagnostics).setMessage(report).setPositiveButton(R.string.close,null);
        if (!p.supported()) d.setNegativeButton(R.string.open_home,(a,i) -> homeSettings());
        else d.setNegativeButton(R.string.help,(a,i) -> shortcutHelp());
        d.show();
    }

    private void editWidgets() {
        int[] ids = widgets();
        String[] options = new String[ids.length+1];
        options[0] = getString(R.string.shared);
        int selected = 0;
        String[] styles = getResources().getStringArray(R.array.looks);
        for (int i=0;i<ids.length;i++) {
            if (ids[i]==editId) selected=i+1;
            Bar b = new Bar(this,false,ids[i]);
            options[i+1] = getString(R.string.editor,i+1)+"  ·  "+styles[b.style]
                    +"\n"+getString(Profiles.custom(this,ids[i])?R.string.separate:R.string.shared);
        }
        new android.app.AlertDialog.Builder(this).setTitle(R.string.scope_title)
                .setSingleChoiceItems(options,selected,(dialog,which)->{
                    dialog.dismiss();
                    editId=which==0?0:ids[which-1];
                    if (editId>0 && java.util.Arrays.binarySearch(widgets(),editId)<0) editId=0;
                    Profiles.detach(this,editId);
                    render();
                }).setNeutralButton(R.string.help_title,(d,i)->info(R.string.scope_title,getString(R.string.scope_help)))
                .setNegativeButton(R.string.close,null).show();
    }

    private void reset() {
        final int id=editId;
        new android.app.AlertDialog.Builder(this).setTitle(id>0?R.string.relink:R.string.reset)
                .setMessage(id>0?R.string.relink_body:R.string.reset_body)
                .setNegativeButton(R.string.no,null)
                .setPositiveButton(id>0?R.string.relink:R.string.reset_ok,(d,i)->{
                    Profiles.reset(this,id);
                    editId=0;
                    render();
                }).show();
    }
    private Pixel pixel;
    private Switch plain;
    private int trial;
    private boolean binding;
    private Switch camera, voice, margins;
    private int voiceTrial, voiceTried;
    private int previewLayout;
    private StyleSamples samples;

    private int tried;
    private TextView status;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        if (state != null) {
            trial = state.getInt("trial", Lens.HIDDEN);
            tried = state.getInt("tried", 0);
            voiceTrial = state.getInt("voiceTrial", 0);
            voiceTried = state.getInt("voiceTried", 0);
        }
        getWindow().setDecorFitsSystemWindows(false);
        setContentView(R.layout.main);
        insets(findViewById(R.id.root));
        setup = new SetupGuide(this);
        boolean fresh = !getSharedPreferences("guide",0).getBoolean("done",false) && widgets().length==0;
        if (state != null) {
            editId = state.getInt("profile",0);
            openStep = state.getInt("page",-1);
        } else if (fresh) {
            openStep = 0;
        } else {
            getSharedPreferences("guide",0).edit().putBoolean("done",true).apply();
        }
        findViewById(R.id.guide).setOnClickListener(v -> setup.open(0));
        findViewById(R.id.scope).setOnClickListener(v -> editWidgets());
        findViewById(R.id.diagnostics).setOnClickListener(v -> check());
        findViewById(R.id.bottom).setOnClickListener(v -> dockGuide());
        findViewById(R.id.reset).setOnClickListener(v -> reset());
        dynamic = findViewById(R.id.dynamic);
        dynamic.setOnCheckedChangeListener((v,on)->{
            if (binding) return;
            Bar.prefs(this).edit().putBoolean("dynamic",on).apply();
            render();
        });
        opacity = findViewById(R.id.opacity);
        opacity.setOnSeekBarChangeListener(new android.widget.SeekBar.OnSeekBarChangeListener(){
            boolean dragging;
            @Override public void onStartTrackingTouch(android.widget.SeekBar v){dragging=true;}
            @Override public void onProgressChanged(android.widget.SeekBar v,int value,boolean user){
                if (!user || binding) return;
                setOpacity(value);
                Bar.prefs(MainActivity.this).edit().putInt("opacity",value).apply();
                if(!dragging) DrawerWidget.refresh(MainActivity.this);
            }
            @Override public void onStopTrackingTouch(android.widget.SeekBar v){
                dragging=false;
                DrawerWidget.refresh(MainActivity.this);
            }
        });
        status = findViewById(R.id.status);
        plain = findViewById(R.id.plain);
        camera = findViewById(R.id.camera);
        voice = findViewById(R.id.voice);
        margins = findViewById(R.id.fullWidth);
        samples = new StyleSamples(this);
        findViewById(R.id.styleChoice).setOnClickListener(v -> samples.show(this::render));
        findViewById(R.id.iconChoice).setOnClickListener(v -> pickIcon());
        findViewById(R.id.shortcutHelp).setOnClickListener(v -> shortcutHelp());
        margins.setOnCheckedChangeListener((v, checked) -> {
            if (binding) return;
            Bar.prefs(this).edit().putBoolean("fullWidth", !checked).apply();
            render();
        });
        plain.setOnCheckedChangeListener((v, checked) -> {
            if (binding) return;
            Pixel.setPreferDrawer(this, checked);
            render();
        });
        voice.setOnCheckedChangeListener((v, checked) -> {
            if (binding) return;
            Bar.prefs(this).edit().putBoolean("mic", checked).apply();
            render();
        });
        camera.setOnCheckedChangeListener((v, checked) -> {
            if (binding) return;
            if (!checked) {
                choose(Lens.HIDDEN);
            } else if (Bar.prefs(this).contains("lastShortcut")) {
                choose(Lens.remembered(this));
            } else {
                // A test can open the camera. Wait for a deliberate tap, and
                // never commit a failed or cancelled trial to the widget.
                binding = true;
                camera.setChecked(false);
                binding = false;
                new android.app.AlertDialog.Builder(this).setTitle(R.string.lens)
                        .setMessage(R.string.lens_first)
                        .setPositiveButton(R.string.help_lens, (d, i) -> {
                            tried = 0;
                            tryNextLens();
                        })
                        .setNeutralButton(R.string.lens_skip, (d, i) -> choose(Lens.remembered(this)))
                        .setNegativeButton(R.string.no, null).show();
            }
        });
        findViewById(R.id.pin).setOnClickListener(v -> {
            if (!new Pixel(this).supported()) { check(); return; }
            AppWidgetManager m = AppWidgetManager.getInstance(this);
            ComponentName widget = new ComponentName(this, DrawerWidget.class);
            try {
                if (m != null && m.isRequestPinAppWidgetSupported()
                        && m.requestPinAppWidget(widget, null, null)) return;
            } catch (IllegalStateException | SecurityException | IllegalArgumentException ignored) {
                // Fall through to the manual widget picker instructions.
            }
            Toast.makeText(this, R.string.manual_pin, Toast.LENGTH_LONG).show();
        });
        findViewById(R.id.access).setOnClickListener(v -> {
            if (!new Pixel(this).isPixel && !FocusService.connected()) { homeSettings(); return; }
            try {
                startActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS));
            } catch (ActivityNotFoundException | SecurityException e) {
                Toast.makeText(this, R.string.settings_missing, Toast.LENGTH_LONG).show();
            }
        });
    }

    @Override protected void onResume() {
        super.onResume();
        pixel = new Pixel(this);
        render();
        if (openStep>=0) {
            setup.open(openStep);
            openStep=-1;
        } else setup.refresh();
        if (voiceTrial != 0) {
            int pending = voiceTrial;
            voiceTrial = 0;
            boolean more = (voiceTried & (1 << Lens.alternate(pending))) == 0
                    && Lens.voiceRoute(this, Lens.alternate(pending)) != null;
            new android.app.AlertDialog.Builder(this).setTitle(R.string.voice_check)
                    .setPositiveButton(R.string.keep, (dialog, which) -> {
                        Bar.prefs(this).edit().putInt("voiceMode",pending).putBoolean("mic",true).apply();
                        render();
                    })
                    .setNegativeButton(more ? R.string.try_next : R.string.voice_no, (dialog, which) -> {
                        if (more) tryVoice(true);
                        else voiceHelp();
                    }).setNeutralButton(R.string.no, null).show();
        } else if (trial != Lens.HIDDEN) {
            int pending = trial;
            trial = Lens.HIDDEN;
            new android.app.AlertDialog.Builder(this)
                    .setTitle(R.string.lens_confirm)
                    .setPositiveButton(R.string.keep, (dialog, which) -> choose(pending))
                    .setNegativeButton(R.string.try_next, (dialog, which) -> tryNextLens())
                    .setNeutralButton(R.string.no, null).show();
        }
    }

    @Override protected void onSaveInstanceState(Bundle state) {
        state.putInt("profile",editId);
        state.putInt("page",setup.step);
        state.putInt("trial", trial);
        state.putInt("tried", tried);
        state.putInt("voiceTrial", voiceTrial);
        state.putInt("voiceTried", voiceTried);
        super.onSaveInstanceState(state);
    }

    @Override protected void onDestroy() {
        if (setup!=null) setup.close();
        super.onDestroy();
    }

    private void setOpacity(int value) {
        ((TextView)findViewById(R.id.percent)).setText(value+"%");
        ((android.widget.ImageView)findViewById(R.id.backdrop)).setImageAlpha(Math.round(2.55f*value));
    }

    private void tryVoice(boolean test) {
        int first = Bar.prefs(this).getInt("voiceMode", Lens.CLASSIC_VOICE);
        for (int mode : new int[]{first, Lens.alternate(first)}) {
            if (test && (voiceTried & (1 << mode)) != 0) continue;
            Intent target = Lens.voiceRoute(this, mode);
            if (target == null) continue;
            if (test) {
                voiceTrial = mode;
                voiceTried |= 1 << mode;
            }
            try {
                startActivity(target);
                return;
            } catch (ActivityNotFoundException | SecurityException ignored) {
                voiceTrial = 0;
            }
        }
        voiceHelp();
    }

    private void voiceHelp() {
        new android.app.AlertDialog.Builder(this).setTitle(R.string.voice)
                .setMessage(R.string.voice_help).setNegativeButton(R.string.close, null)
                .setPositiveButton(R.string.google_info, (dialog, which) -> {
                    try {
                        startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                                android.net.Uri.parse("package:com.google.android.googlequicksearchbox")));
                    } catch (ActivityNotFoundException | SecurityException ignored) {
                        Toast.makeText(this, R.string.mic_fail, Toast.LENGTH_LONG).show();
                    }
                }).show();
    }

    private void pickIcon() {
        Bar bar = new Bar(this, true);
        String[] items = getResources().getStringArray(R.array.icons);
        int selected = bar.lead;
        float density = getResources().getDisplayMetrics().density;
        android.widget.ArrayAdapter<String> adapter =
                new android.widget.ArrayAdapter<String>(this, R.layout.choice, items) {
            @Override public View getView(int pos, View recycled, android.view.ViewGroup parent) {
                android.widget.CheckedTextView row = (android.widget.CheckedTextView)
                        super.getView(pos, recycled, parent);
                int resource = bar.iconFor(pos);
                android.graphics.drawable.Drawable d = MainActivity.this.getDrawable(resource).mutate();
                d.setBounds(0, 0, Math.round(26*density), Math.round(26*density));
                row.setCompoundDrawablesRelative(d, null, null, null);
                row.setChecked(pos == selected);
                return row;
            }
        };
        new android.app.AlertDialog.Builder(this)
                .setTitle(R.string.leading)
                .setSingleChoiceItems(adapter, selected, (dialog, which) -> {
                    Bar.prefs(this).edit().putInt("lead", which).apply();
                    dialog.dismiss();
                    render();
                }).setNegativeButton(R.string.no, null).show();
    }

    private void shortcutHelp() {
        tried = 0;
        voiceTried = 0;
        new android.app.AlertDialog.Builder(this).setTitle(R.string.help)
                .setItems(new String[]{getString(R.string.help_lens), getString(R.string.help_mic)},
                        (dialog, index) -> {
                            if (index == 0) tryNextLens();
                            else tryVoice(true);
                        }).setNegativeButton(R.string.close, null).show();
    }

    private void tryNextLens() {
        int preferred = Lens.effective(this, Lens.selected(this));
        if (preferred == Lens.HIDDEN) preferred = Lens.remembered(this);
        while ((trial = Lens.suggest(this, preferred, tried)) != Lens.HIDDEN) {
            tried |= 1 << trial;
            Intent target = Lens.find(this, trial);
            if (target == null) continue;
            try {
                startActivity(target);
                return;
            } catch (ActivityNotFoundException | SecurityException ignored) {
                // A package update can invalidate a previously advertised link.
            }
        }
        new android.app.AlertDialog.Builder(this).setTitle(R.string.lens)
                .setMessage(R.string.lens_fail).setPositiveButton(R.string.close, null).show();
    }

    private void choose(int mode) {
        Lens.select(this, mode);
        render();
    }

    private void render() {
        binding = true;
        int[] ids=widgets();
        int pos=java.util.Arrays.binarySearch(ids,editId);
        if (pos<0 || !Profiles.custom(this,editId)) editId=0;
        findViewById(R.id.scope).setVisibility(ids.length==0?View.GONE:View.VISIBLE);
        ((TextView)findViewById(R.id.scopeLabel)).setText(editId>0 ? getString(R.string.editor,pos+1) :
                getString(ids.length>0?R.string.shared:R.string.intro));
        ((TextView)findViewById(R.id.reset)).setText(editId>0?R.string.relink:R.string.reset);
        Route r = pixel.route(Pixel.preferDrawer(this));
        boolean ready = pixel.ready();
        boolean connected = FocusService.connected();
        boolean supported = ready || r != Route.UNAVAILABLE;
        status.setText(ready ? R.string.ready : pixel.isPixel ? R.string.inactive : supported ? R.string.other_ok : R.string.absent);
        ((TextView)findViewById(R.id.tip)).setText(ready ? R.string.active :
                !pixel.isPixel ? (supported ? R.string.other_tip : R.string.no_launcher) : connected ? R.string.missing : supported ? R.string.normal : R.string.unavailable);
        ((TextView)findViewById(R.id.access)).setText(connected ? R.string.manage : pixel.isPixel ? R.string.access : R.string.open_home);
        findViewById(R.id.privacy).setVisibility(ready || !pixel.isPixel ? View.GONE : View.VISIBLE);
        plain.setVisibility(pixel.both() && !ready ? View.VISIBLE : View.GONE);
        plain.setChecked(Pixel.preferDrawer(this));
        Bar b = new Bar(this, supported);
        ((TextView)findViewById(R.id.styleChoiceName)).setText(getResources().getStringArray(R.array.looks)[b.style]);
        ((TextView)findViewById(R.id.iconChoiceName)).setText(getResources().getStringArray(R.array.icons)[b.lead]);
        samples.bindSummary(findViewById(R.id.styleChoiceGlyph), b);
        ((android.widget.ImageView)findViewById(R.id.iconChoiceGlyph)).setImageResource(b.icon);
        margins.setChecked(!b.fullWidth);
        dynamic.setChecked(b.dynamic);
        opacity.setProgress(b.opacity);
        if (previewLayout != b.layout) {
            android.widget.FrameLayout preview = findViewById(R.id.previewBox);
            preview.removeAllViews();
            getLayoutInflater().inflate(b.layout, preview, true);
            previewLayout = b.layout;
            View tap = preview.findViewById(R.id.tap);
            tap.setClickable(false);
            tap.setFocusable(false);
            tap.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS);
            preview.findViewById(R.id.mic).setOnClickListener(v -> tryVoice(false));
        }
        ((android.widget.ImageView)findViewById(R.id.backdrop)).setImageResource(b.backdrop);
        setOpacity(b.opacity);
        int side = b.inset(getResources().getDisplayMetrics().density);
        findViewById(R.id.frame).setPadding(side, 0, side, 0);
        android.widget.ImageView lead = findViewById(R.id.lead);
        lead.setVisibility(b.lead == Bar.NONE ? View.GONE : View.VISIBLE);
        lead.setImageResource(b.icon);
        ((TextView)findViewById(R.id.hint)).setText(!supported ? getString(R.string.name) :
                b.caption ? getString(R.string.caption) : "");
        android.widget.ImageView lens = findViewById(R.id.lens);
        lens.setVisibility(b.lens == null ? View.GONE : View.VISIBLE);
        lens.setImageResource(b.lensIcon);
        lens.setContentDescription(getString(b.mode == Lens.GOOGLE_APP ? R.string.google_open : R.string.lens_open));
        lens.setOnClickListener(v -> {
            if (b.lens == null) return;
            try {
                startActivity(b.lens);
            } catch (ActivityNotFoundException | SecurityException e) {
                tried = 1 << b.mode;
                tryNextLens();
            }
        });
        findViewById(R.id.mic).setVisibility(b.mic == null ? View.GONE : View.VISIBLE);
        boolean hasVoice = Lens.voice(this) != null;
        boolean legacy = b.mode == Lens.GOOGLE_APP && Lens.find(this, b.mode) != null;
        boolean hasLens = Lens.suggest(this, b.mode, 0) != Lens.HIDDEN;
        boolean activeLens = b.mode != Lens.HIDDEN && Lens.find(this, b.mode) != null;
        voice.setEnabled(hasVoice);
        voice.setChecked(hasVoice && Bar.prefs(this).getBoolean("mic", false));
        camera.setText(legacy ? R.string.google_title : R.string.lens);
        camera.setEnabled(hasLens || legacy);
        camera.setChecked(activeLens);
        int hint = legacy ? R.string.google_hint :
                !hasLens && !hasVoice ? R.string.both_none :
                !hasLens ? R.string.lens_none : !hasVoice ? R.string.voice_none :
                activeLens || voice.isChecked() ? R.string.short_hint : R.string.off_hint;
        ((TextView)findViewById(R.id.shortcutStatus)).setText(hint);
        binding = false;
        DrawerWidget.refresh(this);
    }
}