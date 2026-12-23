# -*- coding: utf-8 -*-
"""Slice the approved My Planner dashboard reference into reusable PNG assets.

Run:
    python tools/slice_dashboard.py --source assets/source/dashboard_reference.png

Requires Pillow. Coordinates are in the original 1536x864 reference image.
"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw

REGIONS = {
    "00_full_reference": (0, 0, 1536, 864),
    "01_desktop_scenic_background": (0, 34, 1374, 735),
    "02_left_garden_and_sunrise": (0, 34, 294, 735),
    "03_top_title_banner": (280, 34, 1375, 125),
    "04_calendar_outer_panel": (290, 130, 635, 455),
    "05_calendar_inner_grid": (305, 220, 620, 444),
    "06_analog_clock_face": (645, 125, 875, 350),
    "07_clock_date_panel": (640, 350, 875, 470),
    "08_quote_card_full": (880, 140, 1365, 455),
    "09_quote_card_parchment": (895, 165, 1355, 445),
    "10_right_navigation_rail": (1370, 35, 1536, 735),
    "11_navigation_active_button": (1375, 195, 1536, 255),
    "12_today_tasks_panel": (640, 480, 1000, 710),
    "13_statistics_panel": (1005, 480, 1365, 710),
    "14_bottom_music_player_full": (15, 730, 1536, 850),
    "15_music_album_art": (20, 740, 215, 840),
    "16_music_transport_controls": (710, 755, 975, 835),
    "17_playlist_panel": (1215, 740, 1385, 845),
    "18_bottom_right_music_ornament": (1380, 730, 1536, 850),
    "19_bottom_left_books_and_cup": (0, 490, 640, 735),
    "20_top_left_blossoms": (0, 34, 300, 260),
    "21_gold_frame_calendar": (285, 125, 640, 460),
    "22_gold_frame_quote": (875, 135, 1370, 460),
    "23_gold_frame_tasks": (635, 475, 1005, 715),
    "24_gold_frame_statistics": (1000, 475, 1370, 715),
    "25_clock_dial_detail": (650, 130, 870, 350),
    "26_app_title_icon": (345, 45, 405, 112),
    "27_title_left_gold_ornament": (275, 34, 390, 125),
    "28_title_text_and_tagline": (410, 42, 1120, 115),
    "29_title_right_gold_ornament": (1285, 35, 1378, 125),
    "30_calendar_heading_and_month": (300, 132, 625, 224),
    "31_calendar_left_arrow": (305, 175, 350, 218),
    "32_calendar_right_arrow": (575, 175, 620, 218),
    "33_calendar_weekday_labels": (305, 220, 620, 258),
    "34_calendar_day_cells": (305, 255, 620, 444),
    "35_clock_outer_gold_bezel": (645, 125, 875, 350),
    "36_quote_heading_plaque": (980, 145, 1185, 205),
    "37_quote_count_badge": (1210, 145, 1350, 205),
    "38_quote_feather_and_inkwell": (1245, 225, 1365, 445),
    "39_quote_bottom_divider_ornament": (1000, 400, 1235, 430),
    "40_tasks_title_plaque": (685, 480, 950, 525),
    "41_tasks_checkbox_column": (925, 535, 965, 690),
    "42_statistics_donut_chart": (1035, 525, 1160, 660),
    "43_statistics_progress_bar": (1025, 665, 1215, 690),
    "44_player_album_title_tab": (18, 732, 220, 775),
    "45_player_track_info_and_seekbar": (285, 755, 700, 825),
    "46_player_previous_button": (720, 765, 785, 825),
    "47_player_play_button": (785, 755, 860, 830),
    "48_player_next_button": (860, 765, 925, 825),
    "49_player_volume_control": (940, 770, 1065, 820),
    "50_playlist_heading": (1220, 740, 1385, 775),
    "51_playlist_entries": (1220, 775, 1385, 845),
    "52_sidebar_calendar_icon": (1470, 255, 1525, 315),
    "53_sidebar_goals_icon": (1470, 320, 1525, 380),
    "54_sidebar_reports_icon": (1470, 385, 1525, 445),
    "55_sidebar_settings_icon": (1470, 450, 1525, 510),
    "56_sidebar_help_and_exit_icons": (1470, 515, 1525, 680),
    "57_left_bottom_lantern": (220, 535, 350, 700),
    "58_left_bottom_books": (0, 570, 250, 735),
    "59_left_bottom_coffee_cup": (320, 615, 535, 735),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="assets/source/dashboard_reference.png")
    parser.add_argument("--output", default="assets/pieces")
    args = parser.parse_args()
    source = Path(args.source)
    if not source.is_file():
        raise SystemExit("Approved reference image not found: %s" % source)
    image = Image.open(str(source)).convert("RGB")
    if image.size != (1536, 864):
        raise SystemExit("Expected 1536x864 reference, got %s" % (image.size,))
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    manifest = [
        "My Planner — approved dashboard reference slices",
        "Source: %s (1536x864)" % source.name,
        "All assets are exact pixel crops from the approved image.",
        "",
    ]
    thumbs = []
    for name, rect in REGIONS.items():
        crop = image.crop(rect)
        crop.save(str(output / (name + ".png")), optimize=True)
        x1, y1, x2, y2 = rect
        manifest.append("%s.png | x=%d, y=%d, width=%d, height=%d" %
                        (name, x1, y1, x2 - x1, y2 - y1))
        thumb = crop.copy()
        thumb.thumbnail((300, 150))
        thumbs.append((name, thumb))
    (output / "ASSET_MANIFEST.txt").write_text(
        "\n".join(manifest), encoding="utf-8")
    sheet = Image.new("RGB", (960, ((len(thumbs) + 2) // 3) * 190),
                      (20, 35, 55))
    draw = ImageDraw.Draw(sheet)
    for index, (name, thumb) in enumerate(thumbs):
        x = (index % 3) * 320
        y = (index // 3) * 190
        sheet.paste(thumb, (x + 5, y + 28))
        draw.text((x + 5, y + 7), name, fill=(245, 220, 150))
    sheet.save(str(output / "contact_sheet.jpg"), quality=88)
    print("Created %d dashboard image slices in %s" %
          (len(REGIONS), output))


if __name__ == "__main__":
    main()
