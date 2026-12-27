package sk.merko.solanabot;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.provider.Settings;
import android.util.Base64;
import android.view.View;
import android.webkit.JsResult;
import android.util.Log;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

import androidx.credentials.CreateCredentialResponse;
import androidx.credentials.CreatePasswordRequest;
import androidx.credentials.CredentialManager;
import androidx.credentials.CredentialManagerCallback;
import androidx.credentials.GetCredentialRequest;
import androidx.credentials.GetCredentialResponse;
import androidx.credentials.GetPasswordOption;
import androidx.credentials.PasswordCredential;
import androidx.credentials.exceptions.CreateCredentialException;
import androidx.credentials.exceptions.GetCredentialCancellationException;
import androidx.credentials.exceptions.GetCredentialException;

import com.chaquo.python.Python;
import com.google.android.libraries.identity.googleid.GetSignInWithGoogleOption;
import com.google.android.libraries.identity.googleid.GoogleIdTokenCredential;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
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
        // potvrdzovacie okná s názvom a logom aplikácie namiesto adresy 127.0.0.1
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onJsConfirm(WebView view, String url, String message, JsResult result) {
                new AlertDialog.Builder(MainActivity.this)
                        .setIcon(R.drawable.icon)
                        .setTitle("Drax")
                        .setMessage(message)
                        .setPositiveButton("OK", (d, w) -> result.confirm())
                        .setNegativeButton("Zrušiť", (d, w) -> result.cancel())
                        .setOnCancelListener(d -> result.cancel())
                        .show();
                return true;
            }
        });
        // bez automatického dopĺňania stránky, ktoré by ponúkalo heslo pre 127.0.0.1
        if (Build.VERSION.SDK_INT >= 26) {
            web.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        }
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

            @JavascriptInterface
            public String googleLogo() {
                return MainActivity.this.googleLogo();
            }

            @JavascriptInterface
            public void saveLogin(String name, String password) {
                runOnUiThread(() -> savePassword(name, password));
            }

            @JavascriptInterface
            public void savedLogin() {
                runOnUiThread(MainActivity.this::offerPassword);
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

    /** Heslo sa uloží pod aplikáciou Drax, takže telefón pri ňom ukáže jej názov a logo. */
    private void savePassword(String name, String password) {
        CredentialManager.create(this).createCredentialAsync(this,
                new CreatePasswordRequest(name, password), null, mainThread(),
                new CredentialManagerCallback<CreateCredentialResponse, CreateCredentialException>() {
                    @Override
                    public void onResult(CreateCredentialResponse response) {
                        web.loadUrl(PANEL);
                    }

                    @Override
                    public void onError(CreateCredentialException error) {
                        web.loadUrl(PANEL);      // uloženie hesla je dobrovoľné
                    }
                });
    }

    private void offerPassword() {
        GetCredentialRequest request = new GetCredentialRequest.Builder()
                .addCredentialOption(new GetPasswordOption())
                .build();
        CredentialManager.create(this).getCredentialAsync(this, request, null, mainThread(),
                new CredentialManagerCallback<GetCredentialResponse, GetCredentialException>() {
                    @Override
                    public void onResult(GetCredentialResponse response) {
                        if (response.getCredential() instanceof PasswordCredential) {
                            PasswordCredential saved = (PasswordCredential) response.getCredential();
                            web.evaluateJavascript("fill(" + JSONObject.quote(saved.getId()) + ","
                                    + JSONObject.quote(saved.getPassword()) + ")", null);
                        }
                    }

                    @Override
                    public void onError(GetCredentialException error) {
                        Log.i("Drax", "Uložené heslo: " + error.getMessage());
                    }
                });
    }

    /** Logo Google z oficiálnej knižnice play-services-base, ako obrázok pre stránku. */
    private String googleLogo() {
        int id = getResources().getIdentifier("googleg_standard_color_18", "drawable", getPackageName());
        Bitmap logo = id == 0 ? null : BitmapFactory.decodeResource(getResources(), id);
        if (logo == null) {
            return "";
        }
        ByteArrayOutputStream png = new ByteArrayOutputStream();
        logo.compress(Bitmap.CompressFormat.PNG, 100, png);
        return "data:image/png;base64," + Base64.encodeToString(png.toByteArray(), Base64.NO_WRAP);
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
