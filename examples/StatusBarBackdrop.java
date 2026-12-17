package local.eq100.ui;

import android.app.UiModeManager;
import android.content.Context;
import android.content.res.Configuration;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.util.AttributeSet;
import android.view.View;

/** Paint only the space behind the EQ100 status icons. No touch, storage, or background service. */
public final class StatusBarBackdrop extends View {
    private final Paint fill = new Paint();
    private boolean night;
    public StatusBarBackdrop(Context context, AttributeSet attrs) {
        super(context, attrs);
        setClickable(false);
        setFocusable(false);
        refresh(getResources().getConfiguration());
    }
    private void refresh(Configuration config) {
        boolean next = (config.uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
        try {
            UiModeManager manager = (UiModeManager) getContext().getSystemService(Context.UI_MODE_SERVICE);
            if (manager != null) {
                int selected = manager.getNightMode();
                if (selected == UiModeManager.MODE_NIGHT_YES) next = true;
                if (selected == UiModeManager.MODE_NIGHT_NO) next = false;
            }
        } catch (RuntimeException ignored) {
            // Fall back to the configuration delivered by Android.
        }
        if (night != next) { night = next; invalidate(); }
    }
    @Override protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        refresh(getResources().getConfiguration());
    }
    @Override protected void onConfigurationChanged(Configuration config) {
        super.onConfigurationChanged(config);
        refresh(config);
    }
    @Override public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if (focused) refresh(getResources().getConfiguration());
    }
    @Override protected void onWindowVisibilityChanged(int visibility) {
        super.onWindowVisibilityChanged(visibility);
        if (visibility == VISIBLE) refresh(getResources().getConfiguration());
    }
    @Override protected void onDraw(Canvas canvas) {
        if (night) { canvas.drawColor(0xff242340); return; }
        final int w = getWidth(), h = getHeight();
        fill.setColor(0xffa4defd);
        canvas.drawRect(0,0,w,h/3,fill);
        fill.setColor(0xffa5dcfc);
        canvas.drawRect(0,h/3,w,2*h/3,fill);
        fill.setColor(0xffa7dbfb);
        canvas.drawRect(0,2*h/3,w,h,fill);
    }
}
