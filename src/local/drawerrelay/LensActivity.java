package local.drawerrelay;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.os.Bundle;
import android.widget.Toast;

/** Provides the caller required by Google Lens, including on a cold start. */
public final class LensActivity extends Activity {
    private static final int REQUEST_LENS = 1;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        // Android reconnects a pending result when it recreates the caller.
        if (state != null) return;

        // Resolve again at tap time. Never forward an incoming intent or extras.
        Intent target = Lens.direct(this);
        if (target != null) {
            try {
                startActivityForResult(target, REQUEST_LENS);
                return;
            } catch (ActivityNotFoundException | SecurityException ignored) {
                // The Google app may have changed since the widget was drawn.
            }
        }
        Toast.makeText(this, R.string.lens_none, Toast.LENGTH_SHORT).show();
        finish();
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        // Discard any returned content, including when the user presses Back.
        finish();
    }
}
