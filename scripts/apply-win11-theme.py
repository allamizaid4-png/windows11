#!/usr/bin/env python3
"""Apply a Windows 11-inspired Fluent-style skin and original UI sounds to Winlator."""
from pathlib import Path
import math
import struct
import sys
import wave
import xml.etree.ElementTree as ET

ANDROID = "{http://schemas.android.com/apk/res/android}"


def fail(message):
    raise SystemExit(message)


def set_style_item(root, style_name, item_name, value):
    styles = [style for style in root.findall("style") if style.get("name") == style_name]
    if len(styles) != 1:
        fail(f"Expected one style named {style_name}, found {len(styles)}")
    style = styles[0]
    item = next((item for item in style.findall("item") if item.get("name") == item_name), None)
    if item is None:
        item = ET.SubElement(style, "item", {"name": item_name})
    item.text = value


def write_xml(path, root):
    ET.register_namespace("android", "http://schemas.android.com/apk/res/android")
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def replace_once(path, old, new):
    content = path.read_text(encoding="utf-8")
    count = content.count(old)
    if count != 1:
        fail(f"Expected exactly one patch anchor in {path}, found {count}: {old[:90]!r}")
    path.write_text(content.replace(old, new, 1), encoding="utf-8")


def apply_styles(styles_path, res_dir):
    tree = ET.parse(styles_path)
    root = tree.getroot()

    palettes = {
        "AppThemeLight": {
            "colorAccent": "#0078D4",
            "colorPrimary": "#F3F3F3",
            "colorPrimaryDark": "#E7E7E7",
            "colorControlNormal": "#686868",
            "colorPrimaryText": "#1A1A1A",
            "colorSecondaryText": "#5F5F5F",
            "colorPrimarySurface": "#F3F3F3",
            "colorSecondarySurface": "#FFFFFF",
            "colorPrimaryVariant": "#DCEAF7",
            "colorSecondaryVariant": "#E5E5E5",
            "colorError": "#C42B1C",
            "colorControlActivated": "#0078D4",
            "android:statusBarColor": "#E7E7E7",
            "android:navigationBarColor": "#F3F3F3",
            "android:windowLightStatusBar": "true",
            "android:windowLightNavigationBar": "true",
        },
        "AppThemeDark": {
            "colorAccent": "#60CDFF",
            "colorPrimary": "#202020",
            "colorPrimaryDark": "#171717",
            "colorControlNormal": "#8A8A8A",
            "colorPrimaryText": "#F9F9F9",
            "colorSecondaryText": "#C5C5C5",
            "colorPrimarySurface": "#202020",
            "colorSecondarySurface": "#2B2B2B",
            "colorPrimaryVariant": "#383838",
            "colorSecondaryVariant": "#343434",
            "colorError": "#FF6B6B",
            "colorControlActivated": "#60CDFF",
            "android:statusBarColor": "#171717",
            "android:navigationBarColor": "#202020",
            "android:windowLightStatusBar": "false",
            "android:windowLightNavigationBar": "false",
        },
    }

    changed = 0
    for style_name, values in palettes.items():
        if not any(style.get("name") == style_name for style in root.findall("style")):
            fail(f"Missing expected theme style: {style_name}")
        for name, value in values.items():
            set_style_item(root, style_name, name, value)
            changed += 1

    style_values = {
        "Toolbar": {
            "android:background": "?attr/colorPrimarySurface",
            "titleTextColor": "?attr/colorPrimaryText",
        },
        "BaseButton": {
            "android:layout_height": "44dp",
            "android:textSize": "15sp",
            "android:paddingLeft": "18dp",
            "android:paddingRight": "18dp",
        },
        "ButtonNeutral": {
            "android:background": "@drawable/win11_button_neutral",
            "android:textColor": "?attr/colorPrimaryText",
        },
        "ButtonPositive": {
            "android:background": "@drawable/win11_button_positive",
            "android:textColor": "#FFFFFF",
        },
        "ComboBox": {
            "android:layout_height": "44dp",
            "android:background": "@drawable/win11_combo_box",
        },
        "MultiSelectionComboBox": {
            "android:layout_height": "44dp",
            "android:background": "@drawable/win11_combo_box",
        },
        "EditText": {
            "android:layout_height": "44dp",
            "android:background": "@drawable/win11_edit_text",
        },
        "FieldSet": {
            "android:paddingLeft": "12dp",
            "android:paddingRight": "12dp",
            "android:paddingTop": "18dp",
            "android:paddingBottom": "12dp",
        },
        "FieldSetLabel": {
            "android:textColor": "?attr/colorAccent",
        },
    }
    for style_name, values in style_values.items():
        for name, value in values.items():
            set_style_item(root, style_name, name, value)
            changed += 1

    write_xml(styles_path, root)

    # Round existing card borders while preserving their theme-aware colors.
    for filename, radius, fill_attr in (
        ("bordered_panel.xml", "12dp", "?attr/colorSecondarySurface"),
        ("file_grid_item_background.xml", "10dp", "?attr/colorPrimarySurface"),
    ):
        path = res_dir / "drawable" / filename
        if not path.exists():
            fail(f"Missing expected drawable: {path}")
        drawable_tree = ET.parse(path)
        drawable_root = drawable_tree.getroot()
        corners = drawable_root.find("corners")
        if corners is None:
            corners = ET.SubElement(drawable_root, "corners")
        corners.set(ANDROID + "radius", radius)
        solid = drawable_root.find("solid")
        if solid is None:
            solid = ET.SubElement(drawable_root, "solid")
        solid.set(ANDROID + "color", fill_attr)
        write_xml(path, drawable_root)

    drawable_dir = res_dir / "drawable"
    drawable_dir.mkdir(parents=True, exist_ok=True)
    drawables = {
        "win11_button_neutral.xml": """<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_pressed="true"><shape android:shape="rectangle"><solid android:color="?attr/colorPrimaryVariant"/><stroke android:width="1dp" android:color="?attr/colorAccent"/><corners android:radius="8dp"/></shape></item>
    <item android:state_focused="true"><shape android:shape="rectangle"><solid android:color="?attr/colorSecondarySurface"/><stroke android:width="1dp" android:color="?attr/colorAccent"/><corners android:radius="8dp"/></shape></item>
    <item><shape android:shape="rectangle"><solid android:color="?attr/colorSecondarySurface"/><stroke android:width="1dp" android:color="?attr/colorSecondaryVariant"/><corners android:radius="8dp"/></shape></item>
</selector>
""",
        "win11_button_positive.xml": """<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_pressed="true"><shape android:shape="rectangle"><solid android:color="#005A9E"/><corners android:radius="8dp"/></shape></item>
    <item android:state_focused="true"><shape android:shape="rectangle"><solid android:color="?attr/colorAccent"/><stroke android:width="2dp" android:color="?attr/colorPrimaryText"/><corners android:radius="8dp"/></shape></item>
    <item><shape android:shape="rectangle"><solid android:color="?attr/colorAccent"/><corners android:radius="8dp"/></shape></item>
</selector>
""",
        "win11_combo_box.xml": """<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_pressed="true"><shape android:shape="rectangle"><solid android:color="?attr/colorPrimaryVariant"/><stroke android:width="1dp" android:color="?attr/colorAccent"/><corners android:radius="8dp"/></shape></item>
    <item android:state_focused="true"><shape android:shape="rectangle"><solid android:color="?attr/colorSecondarySurface"/><stroke android:width="2dp" android:color="?attr/colorAccent"/><corners android:radius="8dp"/></shape></item>
    <item><shape android:shape="rectangle"><solid android:color="?attr/colorSecondarySurface"/><stroke android:width="1dp" android:color="?attr/colorSecondaryVariant"/><corners android:radius="8dp"/></shape></item>
</selector>
""",
        "win11_edit_text.xml": """<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_focused="true"><shape android:shape="rectangle"><solid android:color="?attr/colorSecondarySurface"/><stroke android:width="2dp" android:color="?attr/colorAccent"/><corners android:radius="8dp"/></shape></item>
    <item><shape android:shape="rectangle"><solid android:color="?attr/colorSecondarySurface"/><stroke android:width="1dp" android:color="?attr/colorSecondaryVariant"/><corners android:radius="8dp"/></shape></item>
</selector>
""",
        "win11_sidebar_background.xml": """<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="?attr/colorSecondarySurface"/>
    <corners android:topLeftRadius="0dp" android:bottomLeftRadius="0dp" android:topRightRadius="16dp" android:bottomRightRadius="16dp"/>
</shape>
""",
    }
    for filename, content in drawables.items():
        (drawable_dir / filename).write_text(content, encoding="utf-8")

    layout_path = res_dir / "layout" / "main_activity.xml"
    layout_tree = ET.parse(layout_path)
    layout_root = layout_tree.getroot()
    nav_found = False
    for element in layout_root.iter():
        if element.get(ANDROID + "id") == "@+id/NavigationView":
            element.set(ANDROID + "background", "@drawable/win11_sidebar_background")
            nav_found = True
    if not nav_found:
        fail("Could not find NavigationView in main_activity.xml")
    write_xml(layout_path, layout_root)
    print(f"Applied Fluent-style theme, rounded controls, and sidebar ({changed} style values).")


def apply_sound_settings(res_dir, source_root):
    strings_path = res_dir / "values" / "strings.xml"
    replace_once(
        strings_path,
        "</resources>",
        '    <string name="enable_ui_sounds">Enable Windows-style interface sounds</string>\n</resources>',
    )

    settings_layout = res_dir / "layout" / "settings_fragment.xml"
    checkbox = """                    <CheckBox
                        android:id="@+id/CBEnableUiSounds"
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="@string/enable_ui_sounds"
                        android:layout_marginTop="8dp" />
"""
    replace_once(settings_layout, "                    </RadioGroup>\n", "                    </RadioGroup>\n\n" + checkbox)

    settings_java = source_root / "app" / "src" / "main" / "java" / "com" / "winlator" / "SettingsFragment.java"
    replace_once(
        settings_java,
        "        rgAppTheme.check(oldAppThemeId);\n",
        "        rgAppTheme.check(oldAppThemeId);\n"
        "        final CheckBox cbEnableUiSounds = view.findViewById(R.id.CBEnableUiSounds);\n"
        '        cbEnableUiSounds.setChecked(preferences.getBoolean("enable_ui_sounds", true));\n',
    )
    replace_once(
        settings_java,
        '            editor.putBoolean("save_mem_on_run_from_steam", cbSaveMemOnRunFromSteam.isChecked());\n',
        '            editor.putBoolean("save_mem_on_run_from_steam", cbSaveMemOnRunFromSteam.isChecked());\n'
        '            editor.putBoolean("enable_ui_sounds", cbEnableUiSounds.isChecked());\n',
    )
    replace_once(
        settings_java,
        '        view.findViewById(R.id.BTConfirm).setOnClickListener((v) -> {\n',
        '        view.findViewById(R.id.BTConfirm).setOnClickListener((v) -> {\n'
        '            UiSoundManager.playClick(context);\n',
    )

    main_java = source_root / "app" / "src" / "main" / "java" / "com" / "winlator" / "MainActivity.java"
    replace_once(
        main_java,
        "import android.view.MenuItem;\n",
        "import android.view.MenuItem;\nimport android.view.View;\n",
    )
    replace_once(
        main_java,
        "        AppUtils.setActivityTheme(this);\n        super.onCreate(savedInstanceState);\n",
        "        AppUtils.setActivityTheme(this);\n        super.onCreate(savedInstanceState);\n        UiSoundManager.initialize(this);\n",
    )
    replace_once(
        main_java,
        "        drawerLayout = findViewById(R.id.DrawerLayout);\n",
        "        drawerLayout = findViewById(R.id.DrawerLayout);\n"
        "        drawerLayout.addDrawerListener(new DrawerLayout.SimpleDrawerListener() {\n"
        "            @Override public void onDrawerOpened(@NonNull View drawerView) {\n"
        "                UiSoundManager.playDrawer(MainActivity.this);\n"
        "            }\n"
        "        });\n",
    )
    replace_once(
        main_java,
        "        navigationView.setNavigationItemSelectedListener(this);\n",
        "        navigationView.setNavigationItemSelectedListener(item -> {\n"
        "            UiSoundManager.playClick(MainActivity.this);\n"
        "            return onNavigationItemSelected(item);\n"
        "        });\n",
    )
    replace_once(
        main_java,
        "        int itemId = menuItem.getItemId();\n",
        "        int itemId = menuItem.getItemId();\n        UiSoundManager.playClick(this);\n",
    )

    ui_sound_java = source_root / "app" / "src" / "main" / "java" / "com" / "winlator" / "UiSoundManager.java"
    ui_sound_java.write_text("""package com.winlator;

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
""", encoding="utf-8")

    raw_dir = res_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    def make_tone(filename, parts, sample_rate=22050):
        samples = []
        for frequency, duration in parts:
            count = max(1, int(sample_rate * duration))
            for index in range(count):
                t = index / sample_rate
                attack = min(1.0, index / max(1, int(sample_rate * 0.008)))
                release = min(1.0, (count - index) / max(1, int(sample_rate * 0.025)))
                envelope = min(attack, release)
                value = math.sin(2.0 * math.pi * frequency * t) * envelope * 0.19
                samples.append(struct.pack("<h", int(max(-1.0, min(1.0, value)) * 32767)))
        with wave.open(str(raw_dir / filename), "wb") as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(sample_rate)
            audio.writeframes(b"".join(samples))

    make_tone("win11_ui_click.wav", [(980.0, 0.055)])
    make_tone("win11_ui_drawer.wav", [(520.0, 0.075), (740.0, 0.095)])
    print("Added two original low-volume interface sounds and an on/off setting.")


def main():
    if len(sys.argv) != 2:
        fail("usage: apply-win11-theme.py path/to/app/src/main/res/values/styles.xml")

    styles_path = Path(sys.argv[1]).resolve()
    if not styles_path.is_file():
        fail(f"Styles file not found: {styles_path}")
    res_dir = styles_path.parent.parent
    source_root = res_dir.parent.parent.parent.parent
    # res_dir is app/src/main/res; four parent steps from res reach the upstream root.
    apply_styles(styles_path, res_dir)
    apply_sound_settings(res_dir, source_root)


if __name__ == "__main__":
    main()
