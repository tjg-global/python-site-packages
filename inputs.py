import string
import sys

import WConio
from WConio import wherex, wherey, gotoxy, clreol, cputs, getch

BACKSPACE = 8, 0
TAB = 9, 0
RETURN = 13, 0
ESCAPE = 27, 0
BREAK = 3, 0
LEFT = 0xe0, 75
RIGHT = 0xe0, 77
HOME = 0xe0, 71
END = 0xe0, 79
DEL = 0xe0, 83
UP = 0xe0, 72
DOWN = 0xe0, 80

ALLOWED_CHARS = string.letters + string.digits + string.punctuation + ' '

def getkey ():
  i, c = getch ()
  if i not in (0, 0xe0):
    return (i, 0)
  else:
    i2, c2 = getch ()
    return (i, i2)

def write_at (x, y, text, clear=True):
  _x, _y = wherex (), wherey ()
  gotoxy (x, y)
  cputs (text)
  if clear: clreol ()
  gotoxy (_x, _y)

def get_line (
  prompt="=> ",
  max_length=sys.maxint,
  match_list=[],
  allowed_chars=ALLOWED_CHARS
):
  left, top, right, bottom, \
   textattr, normattr, \
   videomode, \
   height, width, \
   x, y = WConio.gettextinfo ()
  
  cputs (prompt)
  startx, starty = wherex (), wherey ()
  available_width = width - startx
  max_length = min (max_length, available_width - 1)

  line = []
  line_so_far = ""
  pos = 0

  matches = []
  matches_so_far = ""
  match_pos = 0

  while 1:
    old_line = list (line)
    old_match_pos = match_pos
    keystroke = key, extended_key = getkey ()

    if keystroke == BREAK:
      raise KeyboardInterrupt

    elif keystroke == RETURN:
      gotoxy (0, starty + 1)
      clreol ()
      break

    elif keystroke == BACKSPACE and pos > 0:
      pos -= 1
      del line[pos]

    elif keystroke == DEL and pos < len (line):
      del line[pos]

    elif keystroke == ESCAPE:
      line = []
      pos = 0

    elif keystroke == LEFT and pos > 0:
      pos -= 1

    elif keystroke == RIGHT and pos < len (line):
      pos += 1

    elif keystroke == HOME:
      pos = 0

    elif keystroke == END:
      pos = len (line)

    #
    # Attempt autocompletion
    #
    elif keystroke == TAB and matches:
      line = list (matches[0])
      pos = len (line)

    elif keystroke == DOWN and matches:
      match_pos = (match_pos + 1) % len (matches)

    elif keystroke == UP and matches:
      match_pos = (match_pos - 1) % len (matches)

    elif chr (key) in ALLOWED_CHARS:
      if len (line) < max_length:
        line.insert (pos, chr (key))
        pos += 1

    #
    # Update the display of the text input so far
    #  if it has changed
    #
    if old_line <> line:
      line_so_far = "".join (line)
      gotoxy (startx, starty)
      cputs (line_so_far)
      clreol ()
    gotoxy (startx + pos, starty)

    #
    # If there is a list to match against, check for autocompletion.
    #
    if match_list:
      #
      # If there are fewer than 3 characters in the
      #  text, remove any trace of autocompletion.
      #
      if len (line) < 3:
        matches = []
        write_at (startx, starty + 1, "")
        write_at (startx, starty + 2, "")
      #
      # Try to autocomplete, showing how many matches, or
      #  the exact match if there is just one.
      #
      else:
        matches = [match for match in match_list if match.startswith (line_so_far)]
        matches = matches[match_pos:] + matches[:match_pos]
        if matches:
          if len (matches) == 1:
            write_at (startx, starty + 1, "(%s)" % matches[0])
            write_at (startx, starty + 2, "")
          else:
            write_at (startx, starty + 1, "(%d matches)" % len (matches))
            matches_so_far = ", ".join (matches)
            if len (matches_so_far ) > available_width:
              matches_so_far = matches_so_far[:available_width - 4] + "..."
            write_at (startx, starty + 2, matches_so_far)
        else:
          write_at (startx, starty + 1, "no matches")
          write_at (startx, starty + 2, "")

  return line_so_far

def y_or_n (prompt):
  allowed = ["Y", "YES", "N", "NO"]
  while 1:
    yn = raw_input (prompt).upper ()
    if yn in allowed:
      break
    else:
      print "Please use one of ", ", ".join (allowed)

  return yn[0].upper () == 'Y'

