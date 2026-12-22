# Winlator — Windows 11-inspired edition

This repository builds a customized **Winlator 11.3** Android APK with a Windows 11-inspired visual theme.

It is a customization of Winlator, not a Windows 11 installation or a replacement for the Wine runtime. Windows applications continue to run through Wine inside the Winlator container.

## What is customized

- Fluent-inspired light and dark application palettes, rounded controls, and a refreshed navigation surface.
- Optional original interface click and drawer sounds, with an on/off setting.
- A compact desktop dock layered over the XServer display.
- A Start-style launcher with searchable pinned shortcuts.
- A date/time display and a small Quick tools panel.

## Important limitations

The dock, Start-style launcher, clock, and Quick tools panel are drawn by the Android app over Winlator's display. They are not Microsoft Windows shell components.

- The File Explorer shortcut opens Wine's `explorer.exe`; it does not replace Wine Explorer with the Windows 11 File Explorer.
- Search filters the shortcuts included in this launcher. It does not index every program installed in a container.
- Quick tools provides shortcuts to Winlator/Wine utilities; it is not the Windows 11 Wi-Fi, Bluetooth, notifications, or system-settings center.
- The actual appearance and touch behavior must still be checked on a physical Android device. A successful CI build confirms compilation, not on-device testing.

## Build

The GitHub Actions workflow:

1. Checks out this customization repository on `winlator-windows11-custom`.
2. Fetches the pinned Winlator 11.3 source revision `d8a1a25084afa1530e76cf2739b8aa730624b7f3`.
3. Applies the theme and shell customizations.
4. Runs `./gradlew --no-daemon assembleDebug`.
5. Uploads the APK as the `Winlator-11.3-Windows11-Theme-debug` workflow artifact.

Open the **Actions** tab, select the latest successful **Build Winlator - Windows 11 theme** run, and download its artifact ZIP. Extract the ZIP to get the APK.

## Source and licensing

The application source is based on [brunodev85/winlator-app](https://github.com/brunodev85/winlator-app) at the pinned revision above. Review the upstream project and bundled component licenses before redistributing modified builds.

This project is not affiliated with Microsoft. Windows is a trademark of Microsoft Corporation.
