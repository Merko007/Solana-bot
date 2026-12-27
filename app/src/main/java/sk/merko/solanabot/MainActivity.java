package sk.merko.solanabot;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.provider.Settings;
import android.util.Log;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

import androidx.credentials.CredentialManager;
import androidx.credentials.CredentialManagerCallback;
import androidx.credentials.GetCredentialRequest;
import androidx.credentials.GetCredentialResponse;
import androidx.credentials.exceptions.GetCredentialCancellationException;
import androidx.credentials.exceptions.GetCredentialException;

import com.chaquo.python.Python;
import com.google.android.libraries.identity.googleid.GetSignInWithGoogleOption;
import com.google.android.libraries.identity.googleid.GoogleIdTokenCredential;

import java.util.concurrent.Executor;

/** Okno s panelom bota. */
public class MainActivity extends Activity {
    private static final String PANEL = "http://127.0.0.1:8767/";
    // verejný identifikátor aplikácie u Googlu (nie je to heslo ani tajomstvo)
    private static final String GOOGLE_CLIENT_ID =
            "609464959907-7c78mkjocb37pv1db2d8oiqf2gj6blvh.apps.googleusercontent.com";
    private final Handler handler = new Handler(Looper.getMainLooper());
    private WebView web;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        web = new WebView(this);
        web.setBackgroundColor(0xFF0B0E13);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.setWebChromeClient(new WebChromeClient());   // potvrdzovacie okná (kúpiť, predať)
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                // v aplikácii ostáva iba vlastný panel
                return !"127.0.0.1".equals(request.getUrl().getHost());
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) {
                    view.loadData("<body style='background:#0b0e13;color:#fff;font:18px sans-serif;"
                            + "padding:40px;text-align:center'>Spúšťam bota…</body>",
                            "text/html; charset=utf-8", null);
                    handler.postDelayed(() -> web.loadUrl(PANEL), 1500);
                }
            }
        });
        // Android 15 kreslí pod systémové lišty; rám panel odsadí
        FrameLayout frame = new FrameLayout(this);
        frame.setBackgroundColor(0xFF0B0E13);
        frame.setFitsSystemWindows(true);
        frame.addView(web);
        // jediná vec, ktorú stránka smie od aplikácie chcieť: otvoriť výber Google účtu
        web.addJavascriptInterface(new Object() {
            @JavascriptInterface
            public void google() {
                runOnUiThread(MainActivity.this::signInWithGoogle);
            }
        }, "Drax");
        setContentView(frame);

        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 1);
        }
        askForBattery();
        web.loadUrl(PANEL);
    }

    private void signInWithGoogle() {
        GetCredentialRequest request = new GetCredentialRequest.Builder()
                .addCredentialOption(new GetSignInWithGoogleOption.Builder(GOOGLE_CLIENT_ID).build())
                .build();
        CredentialManager.create(this).getCredentialAsync(this, request, null, mainThread(),
                new CredentialManagerCallback<GetCredentialResponse, GetCredentialException>() {
                    @Override
                    public void onResult(GetCredentialResponse response) {
                        try {
                            GoogleIdTokenCredential google = GoogleIdTokenCredential.createFrom(
                                    response.getCredential().getData());
                            Python.getInstance().getModule("android_main")
                                    .callAttr("google_login", google.getId(), google.getDisplayName());
                            web.loadUrl(PANEL);
                        } catch (Exception error) {
                            failed(error);
                        }
                    }

                    @Override
                    public void onError(GetCredentialException error) {
                        if (!(error instanceof GetCredentialCancellationException)) {
                            failed(error);
                        }
                    }
                });
    }

    private Executor mainThread() {
        return handler::post;
    }

    private void failed(Exception error) {
        Log.e("Drax", "Google prihlásenie", error);
        new AlertDialog.Builder(this)
                .setTitle("Prihlásenie cez Google zlyhalo")
                .setMessage(error.getClass().getSimpleName() + ": " + error.getMessage())
                .setPositiveButton("OK", null)
                .show();
    }

    @Override
    protected void onStart() {
        super.onStart();
        // spustí bota; ak už beží, nič sa nezmení
        Intent service = new Intent(this, BotService.class);
        if (Build.VERSION.SDK_INT >= 26) {
            startForegroundService(service);
        } else {
            startService(service);
        }
    }

    private void askForBattery() {
        PowerManager power = (PowerManager) getSystemService(POWER_SERVICE);
        if (power.isIgnoringBatteryOptimizations(getPackageName())
                || getPreferences(MODE_PRIVATE).getBoolean("asked", false)) {
            return;
        }
        getPreferences(MODE_PRIVATE).edit().putBoolean("asked", true).apply();
        new AlertDialog.Builder(this)
                .setTitle("Aby bot bežal aj v noci")
                .setMessage("V nastaveniach aplikácie zvoľ pre batériu „Bez obmedzení“.")
                .setPositiveButton("Otvoriť nastavenia", (d, w) -> startActivity(new Intent(
                        Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                        Uri.fromParts("package", getPackageName(), null))))
                .setNegativeButton("Neskôr", null)
                .show();
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        web.destroy();
        super.onDestroy();
    }
}
