# Approved dashboard artwork

The approved reference is a 1536x864 screenshot supplied by the project owner.

## Asset slicing

The reference was divided into 25 faithful pixel crops. The local generated pack contains:
- full reference and scenic desktop background
- left garden/sunrise and books/cup scenery
- title banner
- calendar panel and inner calendar grid
- analog clock face and date/time panel
- quote card and parchment region
- right navigation rail and active navigation button
- today's tasks and statistics panels
- full bottom music player, album art, transport controls, playlist panel, and music ornament
- separate gold-frame crops for the main panels

The crop coordinates and names are recorded in `ASSET_MANIFEST.txt`.

## Important implementation rule

These are visual source assets, not a finished interface. Do not display screenshot text as the live UI. Use the crops as decorative backgrounds/frames and place native PyQt widgets above them for dynamic Persian dates, calendar cells, quotes, tasks, statistics, navigation, and music controls. This keeps the layout faithful while preserving real application behavior.

## Source

The original reference image is provided in the project conversation as `1000123279.png`. Keep it as the single source of truth for further slicing; do not substitute a different design.
