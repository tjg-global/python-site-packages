import os, sys

MAGIC_COLOURS_FILENAME = r"o:\magic\clr_std.eng"

def string_to_rgb (s):
  r = int ("0x%s" % s[-2:], 16)
  g = int ("0x%s" % s[-4:-2], 16)
  b = int ("0x%s" % s[-6:-4], 16)
  return r, g, b

def load_magic_colours (filename=MAGIC_COLOURS_FILENAME):
  lines = [i.split (",") for i in open (filename).read ().splitlines ()]
  return [((0, 0, 0), (0, 0, 0))] + [(string_to_rgb (fg[2:]), string_to_rgb (bg[2:])) for name, fg, bg in lines]

try:
  magic_colours = load_magic_colours ()
except:
  magic_colours = []

