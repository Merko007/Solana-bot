package sk.merko.solanabot;

import android.app.Activity;
import android.util.DisplayMetrics;
import android.util.Log;
import android.widget.FrameLayout;

import com.google.android.gms.ads.AdRequest;
import com.google.android.gms.ads.AdSize;
import com.google.android.gms.ads.AdView;
import com.google.android.gms.ads.MobileAds;
import com.google.android.gms.ads.RequestConfiguration;
import com.google.android.ump.ConsentInformation;
import com.google.android.ump.ConsentRequestParameters;
import com.google.android.ump.UserMessagingPlatform;

/** Jeden reklamný pás. So skutočnými číslami sa reklama načíta až po vyriešení súhlasu. */
class Ads {
    private static final String TEST = "ca-app-pub-3940256099942544";
    private final Activity activity;
    private final FrameLayout holder;
    private final ConsentInformation consent;
    private AdView view;

    Ads(Activity activity, FrameLayout holder) {
        this.activity = activity;
        this.holder = holder;
        consent = UserMessagingPlatform.getConsentInformation(activity);
        if (activity.getString(R.string.ads_app_id).startsWith(TEST)) {
            start();                    // ukážkové reklamy Google, súhlas sa pri nich nepýta
            return;
        }
        consent.requestConsentInfoUpdate(activity, new ConsentRequestParameters.Builder().build(),
                () -> UserMessagingPlatform.loadAndShowConsentFormIfRequired(activity, error -> startIfAllowed()),
                error -> {
                    Log.w("Drax", "súhlas s reklamami: " + error.getMessage());
                    startIfAllowed();
                });
        startIfAllowed();               // súhlas z minulého spustenia
    }

    private void startIfAllowed() {
        if (consent.canRequestAds()) {
            start();
        }
    }

    private void start() {
        if (view != null || activity.isDestroyed()) {
            return;
        }
        // učí sa aj mládež: reklamy najviac s hodnotením PG
        MobileAds.setRequestConfiguration(new RequestConfiguration.Builder()
                .setMaxAdContentRating(RequestConfiguration.MAX_AD_CONTENT_RATING_PG).build());
        MobileAds.initialize(activity);
        DisplayMetrics screen = activity.getResources().getDisplayMetrics();
        view = new AdView(activity);
        view.setAdUnitId(activity.getString(R.string.ads_banner_id));
        view.setAdSize(AdSize.getCurrentOrientationAnchoredAdaptiveBannerAdSize(
                activity, (int) (screen.widthPixels / screen.density)));
        holder.addView(view);
        view.loadAd(new AdRequest.Builder().build());
    }

    boolean privacyRequired() {
        return consent.getPrivacyOptionsRequirementStatus()
                == ConsentInformation.PrivacyOptionsRequirementStatus.REQUIRED;
    }

    void privacyForm() {
        UserMessagingPlatform.showPrivacyOptionsForm(activity, error -> startIfAllowed());
    }

    void destroy() {
        if (view != null) {
            view.destroy();
        }
    }
}
