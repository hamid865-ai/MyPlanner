# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
SIZES = [16, 24, 32, 48, 64, 128, 256]

def draw_icon(size):
    im = Image.new("RGBA", (size, size), (7, 25, 47, 255))
    d = ImageDraw.Draw(im)
    m = int(size * .07)
    d.rounded_rectangle((m, m, size-m, size-m), radius=int(size*.18),
                        fill=(10, 34, 59, 255), outline=(224, 181, 91, 255),
                        width=max(1, size//28))
    x0, y0, x1, y1 = int(size*.22), int(size*.25), int(size*.78), int(size*.78)
    d.rounded_rectangle((x0,y0,x1,y1), radius=int(size*.055),
                        fill=(246, 237, 215, 255), outline=(224,181,91,255),
                        width=max(1,size//36))
    d.rounded_rectangle((x0,y0,x1,int(size*.43)), radius=int(size*.05),
                        fill=(204, 153, 55, 255))
    d.rectangle((x0,int(size*.38),x1,int(size*.43)), fill=(204,153,55,255))
    for x in (int(size*.37), int(size*.63)):
        d.rounded_rectangle((x-int(size*.025),int(size*.16),x+int(size*.025),int(size*.34)),
                            radius=max(1,size//70), fill=(250,220,150,255))
    cell = max(1,int(size*.085))
    for row in range(3):
        for col in range(3):
            xx, yy = int(size*.30)+col*int(size*.14), int(size*.49)+row*int(size*.105)
            d.rounded_rectangle((xx,yy,xx+cell,yy+cell), radius=max(1,size//100),
                                fill=(19,54,82,255))
    cx, cy, r = int(size*.73), int(size*.73), int(size*.15)
    d.ellipse((cx-r,cy-r,cx+r,cy+r), fill=(9,31,53,255),
              outline=(244,194,88,255), width=max(1,size//30))
    d.line((cx,cy,cx,cy-int(r*.55)), fill=(255,230,174,255), width=max(1,size//30))
    d.line((cx,cy,cx+int(r*.42),cy+int(r*.18)), fill=(255,230,174,255), width=max(1,size//30))
    return im

images = [draw_icon(s) for s in SIZES]
images[-1].save(OUT/"MyPlanner.ico", format="ICO", sizes=[(s,s) for s in SIZES])
images[-1].save(OUT/"MyPlanner_icon.png")
print("Generated MyPlanner.ico and MyPlanner_icon.png")
