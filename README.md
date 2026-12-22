# Winlator — Windows 11-inspired edition

This repository contains the customization scripts and, after the source-import workflow completes, the modified **Winlator 11.3** Android source.

It is not a Windows 11 installation or a replacement for the Wine runtime. Windows applications continue to run through Wine inside Winlator containers.

## Windows 11-inspired changes

- Fluent-inspired light and dark application palettes, rounded controls, and a refreshed navigation surface.
- Optional original interface click and drawer sounds, with an on/off setting.
- A desktop dock layered over the XServer display.
- A Start-style launcher with searchable pinned shortcuts, a scrollable list, and a no-results message.
- Date/time display, a Quick tools panel, and Android Back handling for the overlay.

## Source import and build

The source is pinned to Winlator 11.3 commit `d8a1a25084afa1530e76cf2739b8aa730624b7f3`.

The **Import Winlator 11.3 source and build** workflow fetches that exact revision, copies its source into this repository while preserving the customization scripts and project workflows, applies the Windows 11-inspired changes, builds the APK, and commits the imported source to `winlator-windows11-custom`.

After import, the **Build Winlator - Windows 11 theme** workflow builds from the source stored in this repository. Before the import is complete, it can still fetch the same pinned source as a fallback.

To obtain the APK, open the **Actions** tab, select the latest successful build, and download the `Winlator-11.3-Windows11-Theme-debug` artifact ZIP. Extract the APK from the ZIP.

## Important limitations

The dock, Start-style launcher, clock, and Quick tools panel are rendered by Android over Winlator's XServer display. They are not Microsoft Windows shell components.

- File Explorer opens Wine's `explorer.exe`; it does not replace Wine Explorer with the Windows 11 File Explorer.
- Search filters the shortcuts included in the launcher. It does not index every program installed in a container.
- Quick tools opens Winlator/Wine utilities; it is not the Windows 11 Wi-Fi, Bluetooth, notification, or full system-settings center.
- CI success confirms that the APK compiles. It does not confirm touch behavior or appearance on a physical tablet; that still needs device testing.

## Source and licensing

The application source comes from [brunodev85/winlator-app](https://github.com/brunodev85/winlator-app) at the pinned revision above. The repository's `LICENSE` is copied from that source revision. Bundled components may carry additional licenses; preserve their notices when redistributing.

This project is not affiliated with Microsoft. Windows is a trademark of Microsoft Corporation.
