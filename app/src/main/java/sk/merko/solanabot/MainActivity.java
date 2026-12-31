package sk.merko.solanabot;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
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
import android.widget.LinearLayout;
import android.widget.Toast;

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

import com.google.android.libraries.identity.googleid.GetSignInWithGoogleOption;
import com.google.android.libraries.identity.googleid.GoogleIdTokenCredential;
import com.google.firebase.FirebaseNetworkException;
import com.google.firebase.auth.FirebaseAuth;
import com.google.firebase.auth.FirebaseAuthInvalidCredentialsException;
import com.google.firebase.auth.FirebaseAuthInvalidUserException;
import com.google.firebase.auth.FirebaseAuthRecentLoginRequiredException;
import com.google.firebase.auth.FirebaseAuthUserCollisionException;
import com.google.firebase.auth.GoogleAuthProvider;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.List;
import java.util.concurrent.Executor;

/** Okno s panelom bota. */
public class MainActivity extends Activity {
    private static final String PANEL = "http://127.0.0.1:8767/";
    private static final List<String> LINKS = Arrays.asList(
            "www.financnasprava.sk", "dataprotection.gov.sk", "www.tradingview.com",
            "policies.google.com");
    private final Handler handler = new Handler(Looper.getMainLooper());
    private WebView web;
    private Ads ads;
    private String start = PANEL;
    private String fileText = "";

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        Cloud.init(this);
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
                Uri url = request.getUrl();
                if ("127.0.0.1".equals(url.getHost())) {
                    return false;
                }
                // von sa otvorí iba náš e-mail a niekoľko odkazov z právnych informácií
                if ("mailto:draxteam.helper@gmail.com".equals(url.toString())
                        || "https".equals(url.getScheme()) && LINKS.contains(url.getHost())) {
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW, url));
                    } catch (ActivityNotFoundException error) {
                        Toast.makeText(MainActivity.this, "Na otvorenie chýba aplikácia", Toast.LENGTH_LONG).show();
                    }
                }
                return true;
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) {
                    view.loadData("<body style='background:#0b0e13;color:#fff;font:18px sans-serif;"
                            + "padding:40px;text-align:center'>Spúšťam bota…</body>",
                            "text/html; charset=utf-8", null);
                    handler.postDelayed(() -> web.loadUrl(start), 300);
                }
            }
        });
        // Android 15 kreslí pod systémové lišty; rám panel odsadí
        FrameLayout frame = new FrameLayout(this);
        frame.setBackgroundColor(0xFF0B0E13);
        frame.setFitsSystemWindows(true);
        // reklama je hore, aby sa na ňu neťukalo omylom pri spodnej ponuke
        LinearLayout column = new LinearLayout(this);
        column.setOrientation(LinearLayout.VERTICAL);
        FrameLayout adHolder = new FrameLayout(this);
        column.addView(adHolder, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT));
        column.addView(web, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0, 1));
        frame.addView(column);
        ads = new Ads(this, adHolder);
        // jediná vec, ktorú stránka smie od aplikácie chcieť: otvoriť výber Google účtu
        web.addJavascriptInterface(new Object() {
            @JavascriptInterface
            public void google() {
                runOnUiThread(MainActivity.this::signInWithGoogle);
            }

            // podľa verzie sa po aktualizácii znova ukáže úvodná stránka
            @JavascriptInterface
            public boolean adsPrivacyRequired() {
                return ads != null && ads.privacyRequired();
            }

            @JavascriptInterface
            public void adsPrivacy() {
                runOnUiThread(() -> ads.privacyForm());
            }

            @JavascriptInterface
            public String version() {
                try {
                    return String.valueOf(getPackageManager().getPackageInfo(getPackageName(), 0).versionCode);
                } catch (PackageManager.NameNotFoundException error) {
                    return "0";
                }
            }

            @JavascriptInterface
            public String googleLogo() {
                return MainActivity.this.googleLogo();
            }

            @JavascriptInterface
            public void signIn(String email, String password, boolean create, boolean offerSave) {
                runOnUiThread(() -> signInWithPassword(email, password, create, offerSave));
            }

            @JavascriptInterface
            public void resetPassword(String email) {
                runOnUiThread(() -> FirebaseAuth.getInstance().sendPasswordResetEmail(email)
                        .addOnSuccessListener(x -> busy("Ak konto existuje, poslali sme naň e-mail."))
                        .addOnFailureListener(MainActivity.this::failed));
            }

            @JavascriptInterface
            public void saveFile(String name, String text) {
                runOnUiThread(() -> {
                    fileText = text;
                    startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT)
                            .addCategory(Intent.CATEGORY_OPENABLE)
                            .setType("text/csv")
                            .putExtra(Intent.EXTRA_TITLE, name), 2);
                });
            }

            @JavascriptInterface
            public void deleteAccount() {
                runOnUiThread(() -> new AlertDialog.Builder(MainActivity.this)
                        .setIcon(R.drawable.icon)
                        .setTitle("Vymazať účet?")
                        .setMessage("Účet, obchody a prihlasovacie konto sa natrvalo zmažú.")
                        .setPositiveButton("Vymazať", (d, w) -> Cloud.delete(() -> web.loadUrl(PANEL),
                                error -> new AlertDialog.Builder(MainActivity.this)
                                        .setTitle("Vymazanie zlyhalo")
                                        .setMessage(error instanceof FirebaseAuthRecentLoginRequiredException
                                                ? "Odhlás sa, znova prihlás a skús to ešte raz."
                                                : explain(error))
                                        .setPositiveButton("OK", null)
                                        .show()))
                        .setNegativeButton("Zrušiť", null)
                        .show());
            }

            @JavascriptInterface
            public void takeOver() {
                runOnUiThread(() -> Cloud.takeOver(() -> web.loadUrl(PANEL), MainActivity.this::failed));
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
        // skúška po zostavení otvára priamo graf zadanej adresy
        String chart = getIntent().getStringExtra("chart");
        if (chart != null && chart.matches("[1-9A-HJ-NP-Za-km-z]{32,44}")) {
            start = PANEL + "graf?name=Graf&pool=" + chart;
        }
        web.loadUrl(start);
    }

    @Override
    public void onBackPressed() {
        web.evaluateJavascript("window.goBack?goBack():false", handled -> {
            if ("true".equals(handled)) {
                return;
            }
            if (web.canGoBack()) {
                web.goBack();
            } else {
                finish();
            }
        });
    }

    @Override
    protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != 2 || result != RESULT_OK || data == null || data.getData() == null) {
            return;
        }
        try (OutputStream out = getContentResolver().openOutputStream(data.getData())) {
            out.write(fileText.getBytes(StandardCharsets.UTF_8));
            Toast.makeText(this, "Uložené", Toast.LENGTH_SHORT).show();
        } catch (Exception error) {
            Toast.makeText(this, "Nepodarilo sa uložiť", Toast.LENGTH_LONG).show();
        }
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

    private static String explain(Exception error) {
        if (error instanceof FirebaseAuthUserCollisionException) {
            return "Konto s týmto e-mailom už existuje, prihlás sa.";
        }
        if (error instanceof FirebaseAuthInvalidCredentialsException
                || error instanceof FirebaseAuthInvalidUserException) {
            return "Nesprávny e-mail alebo heslo.";
        }
        if (error instanceof FirebaseNetworkException) {
            return "Nie je pripojenie na internet.";
        }
        return error.getClass().getSimpleName() + ": " + error.getMessage();
    }

    private void busy(String text) {
        web.evaluateJavascript("if(window.say)say(" + JSONObject.quote(text) + ")", null);
    }

    private void signInWithPassword(String email, String password, boolean create, boolean offerSave) {
        FirebaseAuth auth = FirebaseAuth.getInstance();
        (create ? auth.createUserWithEmailAndPassword(email, password)
                : auth.signInWithEmailAndPassword(email, password))
                .addOnSuccessListener(result -> Cloud.signedIn(result.getUser(), () -> {
                    if (offerSave) {
                        savePassword(email, password);      // po uložení obnoví panel
                    } else {
                        web.loadUrl(PANEL);
                    }
                }, this::failed))
                .addOnFailureListener(this::failed);
    }

    private void signInWithGoogle() {
        GetCredentialRequest request = new GetCredentialRequest.Builder()
                .addCredentialOption(new GetSignInWithGoogleOption.Builder(Cloud.WEB_CLIENT_ID).build())
                .build();
        CredentialManager.create(this).getCredentialAsync(this, request, null, mainThread(),
                new CredentialManagerCallback<GetCredentialResponse, GetCredentialException>() {
                    @Override
                    public void onResult(GetCredentialResponse response) {
                        try {
                            GoogleIdTokenCredential google = GoogleIdTokenCredential.createFrom(
                                    response.getCredential().getData());
                            busy("Prihlasujem…");
                            FirebaseAuth.getInstance()
                                    .signInWithCredential(GoogleAuthProvider.getCredential(google.getIdToken(), null))
                                    .addOnSuccessListener(result -> Cloud.signedIn(result.getUser(),
                                            () -> web.loadUrl(PANEL), MainActivity.this::failed))
                                    .addOnFailureListener(MainActivity.this::failed);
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
        Log.e("Drax", "prihlásenie", error);
        busy("");
        new AlertDialog.Builder(this)
                .setTitle("Prihlásenie zlyhalo")
                .setMessage(explain(error))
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
        if (ads != null) {
            ads.destroy();
        }
        web.destroy();
        super.onDestroy();
    }
}
