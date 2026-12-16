package local.drawerrelay;

import android.accessibilityservice.AccessibilityService;
import android.app.KeyguardManager;
import android.content.Intent;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;

/** No subscribed events. The only caller is the widget's private, immutable broadcast. */
public final class FocusService extends AccessibilityService {
    // All callbacks and widget updates run on this app's main thread.
    private static FocusService instance;

    @Override protected void onServiceConnected() {
        super.onServiceConnected();
        instance = this;
        DrawerWidget.refresh(this);
    }

    @Override public void onSystemActionsChanged() {
        if (instance == this) DrawerWidget.refresh(this);
    }

    @Override public boolean onUnbind(Intent intent) {
        disconnect();
        return super.onUnbind(intent);
    }

    @Override public void onDestroy() {
        disconnect();
        super.onDestroy();
    }

    private void disconnect() {
        if (instance == this) {
            instance = null;
            DrawerWidget.refresh(this);
        }
    }

    static boolean connected() { return instance != null; }

    static boolean available() {
        if (instance == null) return false;
        try {
            for (AccessibilityNodeInfo.AccessibilityAction action : instance.getSystemActions()) {
                if (action.getId() == GLOBAL_ACTION_ACCESSIBILITY_ALL_APPS) return true;
            }
        } catch (IllegalStateException | SecurityException ignored) { }
        return false;
    }

    static boolean openFromWidget() {
        if (!available()) return false;
        try {
            KeyguardManager lock = instance.getSystemService(KeyguardManager.class);
            return lock != null && !lock.isKeyguardLocked()
                    && instance.performGlobalAction(GLOBAL_ACTION_ACCESSIBILITY_ALL_APPS);
        } catch (IllegalStateException | SecurityException e) {
            return false;
        }
    }

    @Override public void onAccessibilityEvent(AccessibilityEvent event) { }
    @Override public void onInterrupt() { }
}