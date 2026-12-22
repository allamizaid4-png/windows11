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
    if count == 0 and new in content:
        # The desired patch is already present; make the build script repeatable.
        return
    if count != 1:
        fail(f"Expected one patch anchor (or an already-applied patch) in {path}, found {count}: {old[:90]!r}")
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
    strings_content = strings_path.read_text(encoding="utf-8")
    if 'name="enable_ui_sounds"' not in strings_content:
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
    settings_content = settings_layout.read_text(encoding="utf-8")
    if 'android:id="@+id/CBEnableUiSounds"' not in settings_content:
        replace_once(settings_layout, "                    </RadioGroup>\n", "                    </RadioGroup>\n\n" + checkbox)

    settings_java = source_root / "app" / "src" / "main" / "java" / "com" / "winlator" / "SettingsFragment.java"
    settings_java_content = settings_java.read_text(encoding="utf-8")
    if "cbEnableUiSounds" not in settings_java_content:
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



def apply_desktop_shell(source_root):
    """Install a lightweight Android-rendered Windows 11-inspired desktop dock over XServer."""
    package_dir = source_root / "app" / "src" / "main" / "java" / "com" / "winlator"
    activity = package_dir / "XServerDisplayActivity.java"
    activity_content = activity.read_text(encoding="utf-8")
    if "new Windows11ShellOverlay(this, winHandler)" not in activity_content:
        replace_once(
            activity,
            "        rootView.addView(inputControlsView);\n",
            "        rootView.addView(inputControlsView);\n"
            "        rootView.addView(new Windows11ShellOverlay(this, winHandler));\n",
        )

    shell = package_dir / "Windows11ShellOverlay.java"
    if not shell.exists():
        shell.write_text("""package com.winlator;

import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.view.inputmethod.InputMethodManager;
import android.os.Handler;
import android.os.Looper;
import android.widget.EditText;
import java.text.SimpleDateFormat;
import java.util.Date;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.util.ArrayList;
import java.util.Locale;

import com.winlator.winhandler.WinHandler;

/**
 * A compact Windows 11-inspired shell overlay for Winlator's XServer display.
 * It is an Android-rendered dock and launcher; Wine remains the Windows runtime.
 */
public final class Windows11ShellOverlay extends FrameLayout {
    private final WinHandler winHandler;
    private final LinearLayout startPanel;
    private final EditText searchBox;
    private final ArrayList<View> launchRows = new ArrayList<>();
    private final Handler clockHandler = new Handler(Looper.getMainLooper());
    private TextView clockView;
    private final Runnable clockTick = new Runnable() {
        @Override public void run() {
            if (clockView != null) {
                String time = new SimpleDateFormat("h:mm a", Locale.getDefault()).format(new Date());
                String date = new SimpleDateFormat("EEE, MMM d", Locale.getDefault()).format(new Date());
                clockView.setText(time + "\\n" + date);
            }
            clockHandler.postDelayed(this, 30000);
        }
    };

    public Windows11ShellOverlay(Context context, WinHandler winHandler) {
        super(context);
        this.winHandler = winHandler;
        setClipChildren(false);
        setClipToPadding(false);

        startPanel = new LinearLayout(context);
        startPanel.setOrientation(LinearLayout.VERTICAL);
        startPanel.setPadding(dp(18), dp(16), dp(18), dp(16));
        startPanel.setBackground(panelBackground());
        startPanel.setVisibility(GONE);
        searchBox = new EditText(context);
        searchBox.setSingleLine(true);
        searchBox.setTextSize(14);
        searchBox.setTextColor(Color.WHITE);
        searchBox.setHintTextColor(0xFFB9C3D0);
        searchBox.setHint("Search apps");
        searchBox.setPadding(dp(12), dp(8), dp(12), dp(8));
        searchBox.setBackground(rippleBackground());
        startPanel.addView(searchBox, new LinearLayout.LayoutParams(
            LayoutParams.MATCH_PARENT, dp(44)));
        searchBox.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
            @Override public void onTextChanged(CharSequence s, int start, int before, int count) {
                String query = s.toString().trim().toLowerCase(Locale.ROOT);
                for (View row : launchRows) {
                    String label = String.valueOf(row.getTag()).toLowerCase(Locale.ROOT);
                    row.setVisibility(query.isEmpty() || label.contains(query) ? VISIBLE : GONE);
                }
            }
            @Override public void afterTextChanged(Editable s) {}
        });
        LayoutParams menuParams = new LayoutParams(dp(292), LayoutParams.WRAP_CONTENT,
            Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL);
        menuParams.bottomMargin = dp(68);
        addView(startPanel, menuParams);
        buildStartPanel();

        LinearLayout dock = new LinearLayout(context);
        dock.setOrientation(LinearLayout.HORIZONTAL);
        dock.setGravity(Gravity.CENTER);
        dock.setPadding(dp(12), dp(7), dp(12), dp(7));
        dock.setBackground(dockBackground());

        TextView start = dockItem("⊞", "Start");
        start.setOnClickListener(v -> startPanel.setVisibility(
            startPanel.getVisibility() == VISIBLE ? GONE : VISIBLE));
        dock.addView(start, itemParams());

        TextView search = dockItem("⌕", "Search");
        search.setOnClickListener(v -> {
            startPanel.setVisibility(VISIBLE);
            searchBox.requestFocus();
            InputMethodManager keyboard = (InputMethodManager)getContext()
                .getSystemService(Context.INPUT_METHOD_SERVICE);
            if (keyboard != null) keyboard.showSoftInput(searchBox, InputMethodManager.SHOW_IMPLICIT);
        });
        dock.addView(search, itemParams());

        TextView files = dockItem("▣", "Files");
        files.setOnClickListener(v -> {
            startPanel.setVisibility(GONE);
            winHandler.exec("explorer.exe");
        });
        dock.addView(files, itemParams());

        TextView terminal = dockItem(">_", "Terminal");
        terminal.setOnClickListener(v -> {
            startPanel.setVisibility(GONE);
            winHandler.exec("cmd.exe");
        });
        dock.addView(terminal, itemParams());

        TextView settings = dockItem("⚙", "Wine");
        settings.setOnClickListener(v -> {
            startPanel.setVisibility(GONE);
            winHandler.exec("winecfg");
        });
        dock.addView(settings, itemParams());

        TextView tray = dockItem("⌃", "Quick settings");
        tray.setOnClickListener(v -> showQuickSettings());
        dock.addView(tray, itemParams());

        clockView = new TextView(context);
        clockView.setTextColor(Color.WHITE);
        clockView.setTextSize(10);
        clockView.setGravity(Gravity.CENTER);
        clockView.setPadding(dp(5), 0, dp(5), 0);
        clockView.setContentDescription("Date and time");
        dock.addView(clockView, new LinearLayout.LayoutParams(dp(76), dp(46)));
        clockHandler.post(clockTick);

        LayoutParams dockParams = new LayoutParams(LayoutParams.WRAP_CONTENT,
            LayoutParams.WRAP_CONTENT, Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL);
        dockParams.bottomMargin = dp(10);
        addView(dock, dockParams);
    }

    private void showQuickSettings() {
        startPanel.setVisibility(GONE);
        LinearLayout panel = new LinearLayout(getContext());
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(16), dp(14), dp(16), dp(14));
        panel.setBackground(panelBackground());

        TextView title = new TextView(getContext());
        title.setText("Quick settings");
        title.setTextColor(Color.WHITE);
        title.setTextSize(18);
        title.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        panel.addView(title);

        addQuickAction(panel, "Display and resolution", "winecfg");
        addQuickAction(panel, "File manager", "explorer.exe");
        addQuickAction(panel, "Terminal", "cmd.exe");

        LayoutParams params = new LayoutParams(dp(280), LayoutParams.WRAP_CONTENT,
            Gravity.BOTTOM | Gravity.END);
        params.bottomMargin = dp(68);
        params.rightMargin = dp(12);
        addView(panel, params);
        panel.setOnClickListener(v -> removeView(panel));
        panel.postDelayed(() -> {
            if (panel.getParent() == this) removeView(panel);
        }, 10000);
    }

    private void addQuickAction(LinearLayout panel, String label, String command) {
        TextView action = new TextView(getContext());
        action.setText(label);
        action.setTextColor(Color.WHITE);
        action.setTextSize(14);
        action.setGravity(Gravity.CENTER_VERTICAL);
        action.setPadding(dp(12), dp(10), dp(12), dp(10));
        action.setBackground(rippleBackground());
        action.setOnClickListener(v -> {
            removeView(panel);
            winHandler.exec(command);
        });
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
            LayoutParams.MATCH_PARENT, dp(44));
        params.topMargin = dp(6);
        panel.addView(action, params);
    }

    private void buildStartPanel() {
        TextView heading = new TextView(getContext());
        heading.setText("Pinned");
        heading.setTextColor(Color.WHITE);
        heading.setTextSize(19);
        heading.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        heading.setPadding(dp(4), 0, 0, dp(12));
        startPanel.addView(heading);

        addLaunchRow("File Explorer", "▣", "explorer.exe");
        addLaunchRow("Terminal", ">_", "cmd.exe");
        addLaunchRow("Wine configuration", "⚙", "winecfg");
        addLaunchRow("Task Manager", "▤", "taskmgr.exe");
        addLaunchRow("Notepad", "▤", "notepad.exe");
        addLaunchRow("Registry Editor", "⚙", "regedit.exe");

        TextView footer = new TextView(getContext());
        footer.setText("Windows 11-inspired shell  •  Winlator");
        footer.setTextColor(0xFFB9C3D0);
        footer.setTextSize(11);
        footer.setPadding(dp(4), dp(14), 0, 0);
        startPanel.addView(footer);
    }

    private void addLaunchRow(String label, String glyph, String command) {
        TextView row = new TextView(getContext());
        row.setText(glyph + "     " + label);
        row.setTag(label);
        row.setTextColor(Color.WHITE);
        row.setTextSize(15);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setPadding(dp(12), dp(12), dp(12), dp(12));
        row.setBackground(rippleBackground());
        row.setOnClickListener(v -> {
            startPanel.setVisibility(GONE);
            winHandler.exec(command);
        });
        startPanel.addView(row, new LinearLayout.LayoutParams(
            LayoutParams.MATCH_PARENT, dp(48)));
        launchRows.add(row);
    }

    private TextView dockItem(String glyph, String description) {
        TextView item = new TextView(getContext());
        item.setText(glyph);
        item.setTextColor(Color.WHITE);
        item.setTextSize(23);
        item.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        item.setGravity(Gravity.CENTER);
        item.setContentDescription(description);
        item.setBackground(rippleBackground());
        return item;
    }

    private LinearLayout.LayoutParams itemParams() {
        return new LinearLayout.LayoutParams(dp(48), dp(46));
    }

    private GradientDrawable dockBackground() {
        GradientDrawable drawable = new GradientDrawable();
        drawable.setColor(0xE62A303B);
        drawable.setCornerRadius(dp(17));
        drawable.setStroke(dp(1), 0x667E8A9B);
        return drawable;
    }

    private GradientDrawable panelBackground() {
        GradientDrawable drawable = new GradientDrawable();
        drawable.setColor(0xF02B313C);
        drawable.setCornerRadius(dp(20));
        drawable.setStroke(dp(1), 0x667E8A9B);
        return drawable;
    }

    private android.graphics.drawable.Drawable rippleBackground() {
        GradientDrawable drawable = new GradientDrawable();
        drawable.setColor(0x333F8EDB);
        drawable.setCornerRadius(dp(10));
        return drawable;
    }

    private int dp(float value) {
        return (int)(value * getResources().getDisplayMetrics().density + 0.5f);
    }
}
        """, encoding="utf-8")
    print("Added the Windows 11-inspired desktop dock and Start launcher to the XServer display layer.")





def polish_desktop_shell(source_root):
    """Polish the overlay lifecycle, responsive Start menu, and Back handling."""
    package_dir = source_root / "app" / "src" / "main" / "java" / "com" / "winlator"
    shell_path = package_dir / "Windows11ShellOverlay.java"
    activity_path = package_dir / "XServerDisplayActivity.java"

    def replace_method(path, start_marker, end_marker, replacement):
        content = path.read_text(encoding="utf-8")
        start = content.find(start_marker)
        if start < 0:
            fail(f"Could not find method start in {path}: {start_marker}")
        end = content.find(end_marker, start + len(start_marker))
        if end < 0:
            fail(f"Could not find method boundary in {path}: {end_marker}")
        content = content[:start] + replacement + content[end:]
        path.write_text(content, encoding="utf-8")

    replace_once(
        shell_path,
        "import android.widget.LinearLayout;\n",
        "import android.widget.LinearLayout;\nimport android.widget.ScrollView;\n",
    )
    replace_once(
        shell_path,
        "    private final ArrayList<View> launchRows = new ArrayList<>();\n",
        "    private final ArrayList<View> launchRows = new ArrayList<>();\n"
        "    private LinearLayout launchList;\n"
        "    private TextView emptyResults;\n"
        "    private LinearLayout quickSettingsPanel;\n"
        "    private Runnable quickSettingsDismiss;\n",
    )
    replace_once(
        shell_path,
        "        LayoutParams menuParams = new LayoutParams(dp(292), LayoutParams.WRAP_CONTENT,\n"
        "            Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL);\n",
        "        int availableHeight = getResources().getDisplayMetrics().heightPixels - dp(104);\n"
        "        int menuHeight = Math.min(dp(420), Math.max(dp(250), availableHeight));\n"
        "        LayoutParams menuParams = new LayoutParams(dp(320), menuHeight,\n"
        "            Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL);\n",
    )
    replace_once(
        shell_path,
        "                String query = s.toString().trim().toLowerCase(Locale.ROOT);\n"
        "                for (View row : launchRows) {\n"
        "                    String label = String.valueOf(row.getTag()).toLowerCase(Locale.ROOT);\n"
        "                    row.setVisibility(query.isEmpty() || label.contains(query) ? VISIBLE : GONE);\n"
        "                }\n",
        "                String query = s.toString().trim().toLowerCase(Locale.ROOT);\n"
        "                int visibleCount = 0;\n"
        "                for (View row : launchRows) {\n"
        "                    String label = String.valueOf(row.getTag()).toLowerCase(Locale.ROOT);\n"
        "                    boolean matches = query.isEmpty() || label.contains(query);\n"
        "                    row.setVisibility(matches ? VISIBLE : GONE);\n"
        "                    if (matches) visibleCount++;\n"
        "                }\n"
        "                if (emptyResults != null) {\n"
        "                    emptyResults.setVisibility(query.isEmpty() || visibleCount > 0 ? GONE : VISIBLE);\n"
        "                }\n",
    )

    replace_method(
        shell_path,
        "    private void showQuickSettings() {\n",
        "    private void addQuickAction(",
        """    private void showQuickSettings() {
        startPanel.setVisibility(GONE);
        if (quickSettingsPanel != null) {
            dismissQuickSettings();
            return;
        }

        LinearLayout panel = new LinearLayout(getContext());
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(16), dp(14), dp(16), dp(14));
        panel.setBackground(panelBackground());
        panel.setClickable(true);
        quickSettingsPanel = panel;

        TextView title = new TextView(getContext());
        title.setText("Quick tools");
        title.setTextColor(Color.WHITE);
        title.setTextSize(18);
        title.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        panel.addView(title);

        addQuickAction(panel, "Display and resolution", "winecfg");
        addQuickAction(panel, "File manager", "explorer.exe");
        addQuickAction(panel, "Terminal", "cmd.exe");
        addQuickAction(panel, "Task Manager", "taskmgr.exe");
        addQuickAction(panel, "Control Panel", "control.exe");

        LayoutParams params = new LayoutParams(dp(280), LayoutParams.WRAP_CONTENT,
            Gravity.BOTTOM | Gravity.END);
        params.bottomMargin = dp(68);
        params.rightMargin = dp(12);
        addView(panel, params);
        panel.setOnClickListener(v -> dismissQuickSettings());

        quickSettingsDismiss = this::dismissQuickSettings;
        clockHandler.postDelayed(quickSettingsDismiss, 15000);
    }

    private void dismissQuickSettings() {
        if (quickSettingsDismiss != null) {
            clockHandler.removeCallbacks(quickSettingsDismiss);
            quickSettingsDismiss = null;
        }
        if (quickSettingsPanel != null) {
            if (quickSettingsPanel.getParent() == this) removeView(quickSettingsPanel);
            quickSettingsPanel = null;
        }
    }

""",
    )

    replace_method(
        shell_path,
        "    private void buildStartPanel() {\n",
        "    private void addLaunchRow(",
        """    private void buildStartPanel() {
        ScrollView scrollView = new ScrollView(getContext());
        scrollView.setFillViewport(true);
        launchList = new LinearLayout(getContext());
        launchList.setOrientation(LinearLayout.VERTICAL);
        scrollView.addView(launchList);
        LinearLayout.LayoutParams scrollParams = new LinearLayout.LayoutParams(
            LayoutParams.MATCH_PARENT, 0, 1.0f);
        scrollParams.topMargin = dp(10);
        startPanel.addView(scrollView, scrollParams);

        TextView heading = new TextView(getContext());
        heading.setText("Pinned apps");
        heading.setTextColor(Color.WHITE);
        heading.setTextSize(19);
        heading.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        heading.setPadding(dp(4), 0, 0, dp(12));
        launchList.addView(heading);

        addLaunchRow("File Explorer", "▣", "explorer.exe");
        addLaunchRow("Terminal", ">_", "cmd.exe");
        addLaunchRow("Wine configuration", "⚙", "winecfg");
        addLaunchRow("Task Manager", "▤", "taskmgr.exe");
        addLaunchRow("Notepad", "▤", "notepad.exe");
        addLaunchRow("Registry Editor", "⚙", "regedit.exe");
        addLaunchRow("Control Panel", "▦", "control.exe");

        emptyResults = new TextView(getContext());
        emptyResults.setText("No apps found");
        emptyResults.setTextColor(0xFFB9C3D0);
        emptyResults.setTextSize(14);
        emptyResults.setGravity(Gravity.CENTER);
        emptyResults.setPadding(dp(8), dp(20), dp(8), dp(20));
        emptyResults.setVisibility(GONE);
        launchList.addView(emptyResults);

        TextView footer = new TextView(getContext());
        footer.setText("Windows 11-inspired shell  •  Winlator");
        footer.setTextColor(0xFFB9C3D0);
        footer.setTextSize(11);
        footer.setPadding(dp(4), dp(14), 0, 0);
        launchList.addView(footer);
    }

""",
    )

    replace_once(
        shell_path,
        "        startPanel.addView(row, new LinearLayout.LayoutParams(\n"
        "            LayoutParams.MATCH_PARENT, dp(48)));\n",
        "        launchList.addView(row, new LinearLayout.LayoutParams(\n"
        "            LayoutParams.MATCH_PARENT, dp(48)));\n",
    )
    replace_once(
        shell_path,
        "        action.setOnClickListener(v -> {\n"
        "            removeView(panel);\n"
        "            winHandler.exec(command);\n"
        "        });\n",
        "        action.setOnClickListener(v -> {\n"
        "            dismissQuickSettings();\n"
        "            winHandler.exec(command);\n"
        "        });\n",
    )

    # Let Android Back close the custom panels before Winlator opens its drawer.
    replace_once(
        activity_path,
        "    private InputControlsView inputControlsView;\n",
        "    private InputControlsView inputControlsView;\n"
        "    private Windows11ShellOverlay windows11ShellOverlay;\n",
    )
    replace_once(
        activity_path,
        "        rootView.addView(new Windows11ShellOverlay(this, winHandler));\n",
        "        windows11ShellOverlay = new Windows11ShellOverlay(this, winHandler);\n"
        "        rootView.addView(windows11ShellOverlay);\n",
    )
    replace_once(
        activity_path,
        "    public void onBackPressed() {\n"
        "        if (environment != null) {\n",
        "    public void onBackPressed() {\n"
        "        if (windows11ShellOverlay != null && windows11ShellOverlay.closePanels()) return;\n"
        "        if (environment != null) {\n",
    )
    replace_once(
        shell_path,
        "    private void addQuickAction(LinearLayout panel, String label, String command) {\n",
        """    public boolean closePanels() {
        boolean wasOpen = startPanel.getVisibility() == VISIBLE || quickSettingsPanel != null;
        if (startPanel.getVisibility() == VISIBLE) {
            startPanel.setVisibility(GONE);
            searchBox.clearFocus();
            InputMethodManager keyboard = (InputMethodManager)getContext()
                .getSystemService(Context.INPUT_METHOD_SERVICE);
            if (keyboard != null) keyboard.hideSoftInputFromWindow(searchBox.getWindowToken(), 0);
        }
        dismissQuickSettings();
        return wasOpen;
    }

    @Override
    protected void onDetachedFromWindow() {
        clockHandler.removeCallbacks(clockTick);
        dismissQuickSettings();
        super.onDetachedFromWindow();
    }

    private void addQuickAction(LinearLayout panel, String label, String command) {
""",
    )
    print("Polished Start scrolling/search, Quick tools lifecycle, and Android Back handling.")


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
    apply_desktop_shell(source_root)
    polish_desktop_shell(source_root)


if __name__ == "__main__":
    main()
