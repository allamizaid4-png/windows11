#!/usr/bin/env python3
"""Apply the first Windows 11-inspired palette to Winlator's Android UI."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

if len(sys.argv) != 2:
    raise SystemExit("usage: apply-win11-theme.py path/to/styles.xml")

path = Path(sys.argv[1])
tree = ET.parse(path)
root = tree.getroot()

ANDROID = "{http://schemas.android.com/apk/res/android}"
palettes = {
    "AppThemeLight": {
        "colorAccent": "#0078D4",
        "colorPrimary": "#F3F3F3",
        "colorPrimaryDark": "#E8E8E8",
        "colorControlNormal": "#C7C7C7",
        "colorPrimaryText": "#1A1A1A",
        "colorSecondaryText": "#5F5F5F",
        "colorPrimarySurface": "#F3F3F3",
        "colorSecondarySurface": "#FFFFFF",
        "colorPrimaryVariant": "#E7F2FB",
        "colorSecondaryVariant": "#DCEAF5",
        "colorError": "#C42B1C",
    },
    "AppThemeDark": {
        "colorAccent": "#60CDFF",
        "colorPrimary": "#202020",
        "colorPrimaryDark": "#171717",
        "colorControlNormal": "#777777",
        "colorPrimaryText": "#F9F9F9",
        "colorSecondaryText": "#C5C5C5",
        "colorPrimarySurface": "#202020",
        "colorSecondarySurface": "#2B2B2B",
        "colorPrimaryVariant": "#383838",
        "colorSecondaryVariant": "#303030",
        "colorError": "#FF6B6B",
    },
}

updated = 0
for style in root.findall("style"):
    name = style.get("name")
    if name not in palettes:
        continue
    for item in style.findall("item"):
        key = item.get("name")
        if key in palettes[name]:
            item.text = palettes[name][key]
            updated += 1

if updated < 20:
    raise SystemExit(f"Expected to update 22 theme values, updated {updated}; refusing to write.")

tree.write(path, encoding="utf-8", xml_declaration=True)
print(f"Applied Windows 11-inspired light/dark palettes ({updated} values).")
