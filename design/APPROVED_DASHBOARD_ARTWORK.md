# Approved dashboard artwork

The approved reference is a 1536x864 screenshot supplied by the project owner.

## Asset slicing

The reference has been divided into **60 exact pixel crops**. The generated asset pack includes:
- full reference and scenic desktop background
- left garden, blossom, sunrise, books, lantern, and coffee scenery
- title banner, app icon, title ornaments, and text region
- calendar frame, heading, month strip, arrows, weekday labels, and day grid
- analog clock face, gold bezel, and date/time panel
- quote card, parchment, heading plaque, count badge, feather/inkwell, and divider ornament
- right navigation rail, active button, and individual navigation icon crops
- today's tasks frame, title plaque, and checkbox column
- statistics frame, donut chart, and progress bar
- bottom music player, album art, title tab, track info, seekbar, separate transport controls, volume control, playlist heading/entries, and gold ornament
- individual gold-frame crops for the major panels

The full crop coordinates and filenames are recorded in `ASSET_MANIFEST.txt`. A contact sheet is included in the generated pack for quick inspection.

## Important implementation rule

These are visual source assets, not a finished interface. Do not display screenshot text as the live UI. Use the crops as decorative backgrounds/frames and place native PyQt widgets above them for dynamic Persian dates, calendar cells, quotes, tasks, statistics, navigation, and music controls. This keeps the layout faithful while preserving real application behavior.

## Source

The original reference image is provided in the project conversation as `1000123279.png`. Keep it as the single source of truth for further slicing; do not substitute a different design.
