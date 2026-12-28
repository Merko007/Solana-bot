package sk.merko.solanabot;

import android.app.Activity;
import android.app.Dialog;
import android.view.ViewGroup;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

/**
 * Graf s históriou z DexScreener v samostatnom okne aplikácie.
 * Toto okno zámerne nemá prístup k funkciám aplikácie (žiadne JavaScript rozhranie).
 */
final class ChartDialog {
    static void show(Activity activity, String pool, String name) {
        if (pool == null || !pool.matches("[1-9A-HJ-NP-Za-km-z]{32,44}")) {
            return;
        }
        Dialog dialog = new Dialog(activity, android.R.style.Theme_Material_NoActionBar);
        LinearLayout layout = new LinearLayout(activity);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setBackgroundColor(0xFF0B0E13);
        layout.setFitsSystemWindows(true);

        TextView title = new TextView(activity);
        title.setText(name);
        title.setTextColor(0xFFFFFFFF);
        title.setTextSize(20);
        title.setPadding(36, 24, 36, 12);
        layout.addView(title);

        WebView web = new WebView(activity);
        web.setBackgroundColor(0xFF0B0E13);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                String host = request.getUrl().getHost();
                return request.isForMainFrame() && (host == null || !host.endsWith("dexscreener.com"));
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) {
                    title.setText(name + ": graf sa nenačítal, skontroluj internet");
                }
            }
        });
        layout.addView(web, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1));

        Button close = new Button(activity);
        close.setText("Zavrieť");
        close.setOnClickListener(v -> dialog.dismiss());
        layout.addView(close);

        dialog.setContentView(layout);
        dialog.setOnDismissListener(d -> web.destroy());
        dialog.show();
        web.loadUrl("https://dexscreener.com/solana/" + pool + "?embed=1&theme=dark&trades=0&info=0");
    }
}
