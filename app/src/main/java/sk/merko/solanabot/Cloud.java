package sk.merko.solanabot;

import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;

import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.google.firebase.FirebaseApp;
import com.google.firebase.FirebaseOptions;
import com.google.firebase.auth.FirebaseAuth;
import com.google.firebase.auth.FirebaseUser;
import com.google.firebase.firestore.DocumentReference;
import com.google.firebase.firestore.DocumentSnapshot;
import com.google.firebase.firestore.FieldValue;
import com.google.firebase.firestore.FirebaseFirestore;
import com.google.firebase.firestore.ListenerRegistration;
import com.google.firebase.firestore.Source;

import java.util.HashMap;
import java.util.Map;
import java.util.function.Consumer;

/**
 * Účet v databáze Firebase: users/{uid}/drax/account = {data, device}.
 * Obchoduje iba zariadenie zapísané v "device", ostatné účet len zobrazujú.
 */
final class Cloud {
    // verejné identifikátory projektu z google-services.json (nie sú to heslá, údaje chránia pravidlá)
    static final String WEB_CLIENT_ID =
            "517150988199-uia917bseo6riaficdb2em87enj3kkr7.apps.googleusercontent.com";
    private static final Handler handler = new Handler(Looper.getMainLooper());
    private static ListenerRegistration listener;
    private static String watched = "";
    private static String lastSent = "";
    private static boolean running;

    static void init(Context context) {
        if (FirebaseApp.getApps(context).isEmpty()) {
            FirebaseApp.initializeApp(context.getApplicationContext(), new FirebaseOptions.Builder()
                    .setApiKey("AIzaSyCPn6AvsNlNDl9oznggz_1LXtaTIPZCT1M")
                    .setApplicationId("1:517150988199:android:b99cd04b753c97400f0882")
                    .setProjectId("drax-9e0ed")
                    .build());
        }
    }

    private static PyObject python() {
        return Python.getInstance().getModule("android_main");
    }

    private static DocumentReference account(String uid) {
        return FirebaseFirestore.getInstance().collection("users").document(uid)
                .collection("drax").document("account");
    }

    /** Po overení totožnosti: stiahne účet a odovzdá ho botovi. */
    static void signedIn(FirebaseUser user, Runnable done, Consumer<Exception> failed) {
        account(user.getUid()).get(Source.SERVER).addOnSuccessListener(doc -> {
            try {
                String bundle = doc.exists() ? doc.getString("data") : "";
                boolean mine = !doc.exists()
                        || python().callAttr("device_id").toString().equals(doc.getString("device"));
                lastSent = "";
                python().callAttr("cloud_login", user.getUid(), user.getEmail(), user.getDisplayName(),
                        bundle == null ? "" : bundle, mine);
                whenApplied(done);
            } catch (Exception error) {
                failed.accept(error);
            }
        }).addOnFailureListener(failed::accept);
    }

    private static void whenApplied(Runnable done) {
        if (python().callAttr("busy").toBoolean()) {
            handler.postDelayed(() -> whenApplied(done), 300);
        } else {
            done.run();
        }
    }

    static void takeOver(Runnable done, Consumer<Exception> failed) {
        String uid = python().callAttr("cloud_uid").toString();
        String me = python().callAttr("device_id").toString();
        DocumentReference ref = account(uid);
        FirebaseFirestore.getInstance().runTransaction(tx -> {
            DocumentSnapshot doc = tx.get(ref);
            tx.update(ref, "device", me);
            return doc.getString("data");
        }).addOnSuccessListener(bundle -> {
            lastSent = "";
            python().callAttr("apply", uid, bundle, false);
            whenApplied(done);
        }).addOnFailureListener(failed::accept);
    }

    /** Zmaže účet v databáze, prihlasovacie konto aj údaje v telefóne. */
    static void delete(Runnable done, Consumer<Exception> failed) {
        FirebaseUser user = FirebaseAuth.getInstance().getCurrentUser();
        String uid = python().callAttr("cloud_uid").toString();
        if (user == null || !user.getUid().equals(uid)) {
            failed.accept(new IllegalStateException("Najprv sa odhlás, znova prihlás a skús to ešte raz."));
            return;
        }
        stop();
        account(uid).delete()
                .continueWithTask(task -> {
                    if (!task.isSuccessful()) {
                        throw task.getException();
                    }
                    return user.delete();
                })
                .addOnSuccessListener(x -> {
                    FirebaseAuth.getInstance().signOut();
                    python().callAttr("delete_account", uid);
                    start();
                    whenApplied(done);
                })
                .addOnFailureListener(error -> {
                    lastSent = "";
                    start();
                    failed.accept(error);
                });
    }

    /** Volá služba na pozadí: sleduje zmeny a posiela účet raz za minútu. */
    static void start() {
        if (!running) {
            running = true;
            handler.postDelayed(Cloud::tick, 5000);
        }
    }

    static void stop() {
        running = false;
        handler.removeCallbacksAndMessages(null);
        if (listener != null) {
            listener.remove();
            listener = null;
            watched = "";
        }
    }

    private static void tick() {
        if (!running) {
            return;
        }
        try {
            sync();
        } catch (Exception error) {
            Log.w("Drax", "Synchronizácia", error);
        }
        handler.postDelayed(Cloud::tick, 60000);
    }

    private static void sync() {
        FirebaseUser user = FirebaseAuth.getInstance().getCurrentUser();
        String uid = python().callAttr("cloud_uid").toString();
        if (user == null || !user.getUid().equals(uid)) {
            return;
        }
        String me = python().callAttr("device_id").toString();
        if (!uid.equals(watched)) {
            if (listener != null) {
                listener.remove();
            }
            watched = uid;
            listener = account(uid).addSnapshotListener((doc, error) -> {
                if (doc == null || !doc.exists() || doc.getMetadata().hasPendingWrites()
                        || me.equals(doc.getString("device")) || doc.getString("data") == null
                        || !uid.equals(python().callAttr("cloud_uid").toString())) {
                    return;
                }
                python().callAttr("apply", uid, doc.getString("data"), true);
            });
        }
        String bundle = python().callAttr("export").toString();
        if (bundle.isEmpty() || bundle.equals(lastSent)) {
            return;
        }
        DocumentReference ref = account(uid);
        FirebaseFirestore.getInstance().runTransaction(tx -> {
            DocumentSnapshot doc = tx.get(ref);
            if (doc.exists() && !me.equals(doc.getString("device"))) {
                return false;       // obchodovanie medzitým prevzalo iné zariadenie
            }
            Map<String, Object> value = new HashMap<>();
            value.put("data", bundle);
            value.put("device", me);
            value.put("updated", FieldValue.serverTimestamp());
            tx.set(ref, value);
            return true;
        }).addOnSuccessListener(sent -> {
            if (sent) {
                lastSent = bundle;
            } else {
                python().callAttr("apply", uid, "", true);
                watched = "";       // nový odber pošle aktuálne údaje
            }
        }).addOnFailureListener(error -> Log.w("Drax", "Odoslanie účtu", error));
    }
}
