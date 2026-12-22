package com.winlator;

import android.content.Context;
import android.media.AudioAttributes;
import android.media.SoundPool;

import androidx.preference.PreferenceManager;

import java.util.HashSet;
import java.util.Set;

/** Small original interface sounds; independent from audio routed into Wine containers. */
public final class UiSoundManager {
    private static SoundPool soundPool;
    private static int clickSoundId;
    private static int drawerSoundId;
    private static final Set<Integer> loadedSounds = new HashSet<>();

    private UiSoundManager() {}

    public static synchronized void initialize(Context context) {
        if (soundPool != null) return;

        AudioAttributes attributes = new AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_ASSISTANCE_SONIFICATION)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
            .build();

        soundPool = new SoundPool.Builder()
            .setMaxStreams(3)
            .setAudioAttributes(attributes)
            .build();

        soundPool.setOnLoadCompleteListener((pool, sampleId, status) -> {
            if (status == 0) {
                synchronized (UiSoundManager.class) {
                    loadedSounds.add(sampleId);
                }
            }
        });

        Context appContext = context.getApplicationContext();
        clickSoundId = soundPool.load(appContext, R.raw.win11_ui_click, 1);
        drawerSoundId = soundPool.load(appContext, R.raw.win11_ui_drawer, 1);
    }

    public static void playClick(Context context) {
        play(context, clickSoundId);
    }

    public static void playDrawer(Context context) {
        play(context, drawerSoundId);
    }

    private static synchronized void play(Context context, int soundId) {
        if (context == null || soundPool == null || soundId == 0) return;
        if (!PreferenceManager.getDefaultSharedPreferences(context.getApplicationContext())
                .getBoolean("enable_ui_sounds", true)) return;
        if (!loadedSounds.contains(soundId)) return;
        soundPool.play(soundId, 0.48f, 0.48f, 1, 0, 1.0f);
    }
}
