# Winlator — Windows 11-inspired edition

This repository contains the imported and customized **Winlator 11.3** Android source, based on upstream commit `d8a1a25084afa1530e76cf2739b8aa730624b7f3`.

It is not a Windows 11 installation or a replacement for the Wine runtime. Windows applications continue to run through Wine inside Winlator containers.

## Windows 11-inspired changes

- Fluent-inspired light and dark application palettes, rounded controls, and a refreshed navigation surface.
- Optional original interface click and drawer sounds, with an on/off setting.
- A centered desktop dock layered over the XServer display.
- A Start-style launcher with searchable pinned shortcuts, a scrollable list, and a no-results message.
- Date/time display, a Quick tools panel, and Android Back handling for the overlay.

## Source layout

The Winlator 11.3 source is stored in this repository at its root. `WINLATOR_SOURCE_REVISION.txt` records the exact upstream source commit.

- `app/`, `gradle/`, `gradlew`, and the Gradle build files are the imported Winlator project.
- `scripts/apply-win11-theme.py` applies the Android theme, sounds, and desktop overlay during the build.
- `.github/workflows/import-winlator-source.yml` documents and automates the pinned source-import process.
- `.github/workflows/build-winlator.yml` builds the source stored in this repository.

## Build and APK

Open the **Actions** tab and run **Build Winlator - Windows 11 theme**, or push source changes to the `winlator-windows11-custom` branch. The workflow builds the debug APK and uploads it as `Winlator-11.3-Windows11-Theme-debug`.

To obtain the APK, open the latest successful build, download its artifact ZIP, and extract the APK.

## Important limitations

The dock, Start-style launcher, clock, and Quick tools panel are rendered by Android over Winlator's XServer display. They are not Microsoft Windows shell components.

- File Explorer opens Wine's `explorer.exe`; it does not replace Wine Explorer with the Windows 11 File Explorer.
- Search filters the shortcuts included in the launcher. It does not index every program installed in a container.
- Quick tools opens Winlator/Wine utilities; it is not the Windows 11 Wi-Fi, Bluetooth, notification, or full system-settings center.
- CI success confirms that the APK compiles. It does not confirm touch behavior or appearance on a physical tablet; that still needs device testing.

## Source and licensing

The application source comes from [brunodev85/winlator-app](https://github.com/brunodev85/winlator-app) at the pinned revision above. The repository's `LICENSE` is copied from that source revision. Bundled components may carry additional licenses; preserve their notices when redistributing.

This project is not affiliated with Microsoft. Windows is a trademark of Microsoft Corporation.
