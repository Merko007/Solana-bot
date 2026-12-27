package sk.merko.solanabot;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;
import android.util.Log;

import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import java.io.File;

/** Drží simulačného bota spustený aj keď je aplikácia na pozadí. */
public class BotService extends Service {
    static final String STOP = "sk.merko.solanabot.STOP";
    private static final String CHANNEL = "bot";
    private Thread worker;
    private PowerManager.WakeLock wakeLock;

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent != null && STOP.equals(intent.getAction())) {
            stopForeground(true);
            stopSelf();
            // Sken môže trvať minúty, preto sa proces ukončí hneď. Stav sa zapisuje atomicky.
            android.os.Process.killProcess(android.os.Process.myPid());
            return START_NOT_STICKY;
        }
        showNotification();
        if (worker == null || !worker.isAlive()) {
            if (wakeLock == null) {
                PowerManager power = (PowerManager) getSystemService(POWER_SERVICE);
                wakeLock = power.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "solanabot:run");
                wakeLock.acquire();
            }
            if (!Python.isStarted()) {
                Python.start(new AndroidPlatform(getApplicationContext()));
            }
            final String data = new File(getFilesDir(), "data").getAbsolutePath();
            worker = new Thread(() -> {
                try {
                    Python.getInstance().getModule("android_main").callAttr("run", data);
                } catch (Throwable error) {
                    Log.e("SolanaBot", "bot skončil chybou", error);
                    stopSelf();
                }
            }, "solana-bot");
            worker.start();
            Cloud.init(this);
            Cloud.start();
        }
        return START_STICKY;
    }

    private void showNotification() {
        NotificationManager manager = getSystemService(NotificationManager.class);
        if (Build.VERSION.SDK_INT >= 26) {
            manager.createNotificationChannel(new NotificationChannel(
                    CHANNEL, "Bot beží", NotificationManager.IMPORTANCE_LOW));
        }
        PendingIntent open = PendingIntent.getActivity(this, 0,
                new Intent(this, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        PendingIntent stop = PendingIntent.getService(this, 1,
                new Intent(this, BotService.class).setAction(STOP), PendingIntent.FLAG_IMMUTABLE);
        Notification.Builder builder = Build.VERSION.SDK_INT >= 26
                ? new Notification.Builder(this, CHANNEL) : new Notification.Builder(this);
        Notification notification = builder
                .setSmallIcon(android.R.drawable.stat_notify_sync)
                .setContentTitle("Drax beží")
                .setContentText("Ťukni pre panel")
                .setContentIntent(open)
                .addAction(new Notification.Action.Builder(null, "Zastaviť", stop).build())
                .setOngoing(true)
                .build();
        if (Build.VERSION.SDK_INT >= 34) {
            startForeground(1, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
        } else {
            startForeground(1, notification);
        }
    }

    @Override
    public void onDestroy() {
        Cloud.stop();
        if (Python.isStarted()) {
            Python.getInstance().getModule("android_main").callAttr("stop");
        }
        if (wakeLock != null && wakeLock.isHeld()) {
            wakeLock.release();
        }
        super.onDestroy();
    }
}
