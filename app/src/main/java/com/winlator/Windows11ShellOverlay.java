package com.winlator;

import android.content.Context;
import androidx.preference.PreferenceManager;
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
import android.widget.ScrollView;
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
    private final boolean lightTheme;
    private final LinearLayout startPanel;
    private final EditText searchBox;
    private final ArrayList<View> launchRows = new ArrayList<>();
    private LinearLayout launchList;
    private TextView emptyResults;
    private LinearLayout quickSettingsPanel;
    private Runnable quickSettingsDismiss;
    private final Handler clockHandler = new Handler(Looper.getMainLooper());
    private TextView clockView;
    private final Runnable clockTick = new Runnable() {
        @Override public void run() {
            if (clockView != null) {
                String time = new SimpleDateFormat("h:mm a", Locale.getDefault()).format(new Date());
                String date = new SimpleDateFormat("EEE, MMM d", Locale.getDefault()).format(new Date());
                clockView.setText(time + "\n" + date);
            }
            clockHandler.postDelayed(this, 30000);
        }
    };

    public Windows11ShellOverlay(Context context, WinHandler winHandler) {
        super(context);
        this.winHandler = winHandler;
        this.lightTheme = PreferenceManager.getDefaultSharedPreferences(context).getBoolean("win11_light_theme", true);
        setClipChildren(false);
        setClipToPadding(false);

        startPanel = new LinearLayout(context);
        startPanel.setOrientation(LinearLayout.VERTICAL);
        startPanel.setPadding(dp(18), dp(16), dp(18), dp(16));
        startPanel.setBackground(panelBackground());
        startPanel.setElevation(dp(18));
        startPanel.setVisibility(GONE);
        searchBox = new EditText(context);
        searchBox.setSingleLine(true);
        searchBox.setTextSize(14);
        searchBox.setTextColor(primaryText());
        searchBox.setHintTextColor(secondaryText());
        searchBox.setHint("Search apps");
        searchBox.setPadding(dp(12), dp(8), dp(12), dp(8));
        searchBox.setBackground(rippleBackground());
        startPanel.addView(searchBox, new LinearLayout.LayoutParams(
            LayoutParams.MATCH_PARENT, dp(44)));
        searchBox.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
            @Override public void onTextChanged(CharSequence s, int start, int before, int count) {
                String query = s.toString().trim().toLowerCase(Locale.ROOT);
                int visibleCount = 0;
                for (View row : launchRows) {
                    String label = String.valueOf(row.getTag()).toLowerCase(Locale.ROOT);
                    boolean matches = query.isEmpty() || label.contains(query);
                    row.setVisibility(matches ? VISIBLE : GONE);
                    if (matches) visibleCount++;
                }
                if (emptyResults != null) {
                    emptyResults.setVisibility(query.isEmpty() || visibleCount > 0 ? GONE : VISIBLE);
                }
            }
            @Override public void afterTextChanged(Editable s) {}
        });
        int availableHeight = getResources().getDisplayMetrics().heightPixels - dp(104);
        int menuHeight = Math.min(dp(420), Math.max(dp(250), availableHeight));
        LayoutParams menuParams = new LayoutParams(dp(320), menuHeight,
            Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL);
        menuParams.bottomMargin = dp(68);
        addView(startPanel, menuParams);
        buildStartPanel();

        LinearLayout dock = new LinearLayout(context);
        dock.setOrientation(LinearLayout.HORIZONTAL);
        dock.setGravity(Gravity.CENTER);
        dock.setPadding(dp(12), dp(7), dp(12), dp(7));
        dock.setBackground(dockBackground());
        dock.setElevation(dp(12));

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
        clockView.setTextColor(primaryText());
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
        if (quickSettingsPanel != null) {
            dismissQuickSettings();
            return;
        }

        LinearLayout panel = new LinearLayout(getContext());
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(16), dp(14), dp(16), dp(14));
        panel.setBackground(panelBackground());
        panel.setElevation(dp(18));
        panel.setClickable(true);
        quickSettingsPanel = panel;

        TextView title = new TextView(getContext());
        title.setText("Quick tools");
        title.setTextColor(primaryText());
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

    public boolean closePanels() {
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
        TextView action = new TextView(getContext());
        action.setText(label);
        action.setTextColor(primaryText());
        action.setTextSize(14);
        action.setGravity(Gravity.CENTER_VERTICAL);
        action.setPadding(dp(12), dp(10), dp(12), dp(10));
        action.setBackground(rippleBackground());
        action.setOnClickListener(v -> {
            dismissQuickSettings();
            winHandler.exec(command);
        });
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
            LayoutParams.MATCH_PARENT, dp(44));
        params.topMargin = dp(6);
        panel.addView(action, params);
    }

    private void buildStartPanel() {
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
        heading.setTextColor(primaryText());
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
        emptyResults.setTextColor(secondaryText());
        emptyResults.setTextSize(14);
        emptyResults.setGravity(Gravity.CENTER);
        emptyResults.setPadding(dp(8), dp(20), dp(8), dp(20));
        emptyResults.setVisibility(GONE);
        launchList.addView(emptyResults);

        TextView footer = new TextView(getContext());
        footer.setText("Windows 11-inspired shell  •  Winlator");
        footer.setTextColor(secondaryText());
        footer.setTextSize(11);
        footer.setPadding(dp(4), dp(14), 0, 0);
        launchList.addView(footer);
    }

    private void addLaunchRow(String label, String glyph, String command) {
        TextView row = new TextView(getContext());
        row.setText(glyph + "     " + label);
        row.setTag(label);
        row.setTextColor(primaryText());
        row.setTextSize(15);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setPadding(dp(12), dp(12), dp(12), dp(12));
        row.setBackground(rippleBackground());
        row.setOnClickListener(v -> {
            startPanel.setVisibility(GONE);
            winHandler.exec(command);
        });
        launchList.addView(row, new LinearLayout.LayoutParams(
            LayoutParams.MATCH_PARENT, dp(48)));
        launchRows.add(row);
    }

    private TextView dockItem(String glyph, String description) {
        TextView item = new TextView(getContext());
        item.setText(glyph);
        item.setTextColor(primaryText());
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
        drawable.setColor(lightTheme ? 0xE6F3F3F3 : 0xE62A303B);
        drawable.setCornerRadius(dp(17));
        drawable.setStroke(dp(1), lightTheme ? 0xFFD0D0D0 : 0x667E8A9B);
        return drawable;
    }

    private GradientDrawable panelBackground() {
        GradientDrawable drawable = new GradientDrawable();
        drawable.setColor(lightTheme ? 0xF0FFFFFF : 0xF02B313C);
        drawable.setCornerRadius(dp(20));
        drawable.setStroke(dp(1), lightTheme ? 0xFFD6D6D6 : 0x667E8A9B);
        return drawable;
    }

    private android.graphics.drawable.Drawable rippleBackground() {
        GradientDrawable drawable = new GradientDrawable();
        drawable.setColor(lightTheme ? 0xFFE8F2FC : 0x333F8EDB);
        drawable.setCornerRadius(dp(10));
        return drawable;
    }

    private int primaryText() { return lightTheme ? 0xFF1B1B1B : Color.WHITE; }

    private int secondaryText() { return lightTheme ? 0xFF606060 : 0xFFB9C3D0; }

    private int dp(float value) {
        return (int)(value * getResources().getDisplayMetrics().density + 0.5f);
    }
}
