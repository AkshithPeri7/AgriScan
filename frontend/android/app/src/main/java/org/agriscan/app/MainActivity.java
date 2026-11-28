package org.agriscan.app;

import android.graphics.Color;
import android.os.Bundle;
import android.view.View;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.core.view.WindowInsetsControllerCompat;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(AgriScanVoicePlugin.class);
        registerPlugin(AgriScanReportPlugin.class);
        super.onCreate(savedInstanceState);

        applySingleSourceWindowInsets();
    }

    /**
     * Sole native Android inset handler (Capacitor SystemBars.insetsHandling = "disable").
     * Applies status bar + display cutout at the top and a single bottom inset (IME height
     * when the keyboard is open, gesture/navigation bar height when closed), zeroing consumed
     * insets downstream so WebView never subtracts keyboard height twice.
     */
    private void applySingleSourceWindowInsets() {
        WindowCompat.setDecorFitsSystemWindows(getWindow(), false);
        getWindow().setStatusBarColor(Color.TRANSPARENT);
        getWindow().setNavigationBarColor(Color.TRANSPARENT);

        int bgGreen = Color.parseColor("#07170E");
        View decorView = getWindow().getDecorView();
        decorView.setBackgroundColor(bgGreen);

        WindowInsetsControllerCompat controller = WindowCompat.getInsetsController(getWindow(), decorView);
        if (controller != null) {
            controller.setAppearanceLightStatusBars(false);
            controller.setAppearanceLightNavigationBars(false);
        }

        View contentView = findViewById(android.R.id.content);
        if (contentView != null) {
            contentView.setBackgroundColor(bgGreen);
            ViewCompat.setOnApplyWindowInsetsListener(contentView, (view, windowInsets) -> {
                Insets barsAndCutout = windowInsets.getInsets(
                    WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout()
                );
                Insets imeInsets = windowInsets.getInsets(WindowInsetsCompat.Type.ime());
                boolean imeVisible = windowInsets.isVisible(WindowInsetsCompat.Type.ime());

                int bottomPadding = imeVisible
                    ? Math.max(barsAndCutout.bottom, imeInsets.bottom)
                    : barsAndCutout.bottom;

                view.setPadding(
                    barsAndCutout.left,
                    barsAndCutout.top,
                    barsAndCutout.right,
                    bottomPadding
                );

                // Clear handled insets instead of returning CONSUMED so keyboard open/close
                // and orientation changes always trigger fresh inset dispatches cleanly.
                return new WindowInsetsCompat.Builder(windowInsets)
                    .setInsets(
                        WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout(),
                        Insets.of(0, 0, 0, 0)
                    )
                    .setInsets(WindowInsetsCompat.Type.ime(), Insets.of(0, 0, 0, 0))
                    .build();
            });
            ViewCompat.requestApplyInsets(contentView);
        }
    }
}
