import pygame
from pygame.locals import *

from utils import *

DEFAULT_FONT_NAME = None
DEFAULT_FONT_SIZE = 36
DEFAULT_FG_COLOUR = (0xff, 0xff, 0xff)
DEFAULT_BG_COLOUR = (0x00, 0x00, 0x00)
DEFAULT_SELECTION_COLOUR = DEFAULT_FG_COLOUR,
DEFAULT_BORDER_W = 2
DEFAULT_HMARGIN = 8
DEFAULT_VMARGIN = 8

def get_key():
  while 1:
    event = pygame.event.poll()
    if event.type == KEYDOWN:
      return event.key
    else:
      pass

def listbox (
  screen,
  items,
  font_name=DEFAULT_FONT_NAME,
  font_size=DEFAULT_FONT_SIZE,
  fg_colour=DEFAULT_FG_COLOUR,
  bg_colour=DEFAULT_BG_COLOUR,
  selection_colour=DEFAULT_SELECTION_COLOUR,
  border_w=DEFAULT_BORDER_W,
  hmargin=DEFAULT_HMARGIN,
  vmargin=DEFAULT_VMARGIN
):
  hmargin += border_w
  vmargin += border_w

  font = pygame.font.Font (font_name, font_size)
  font_h = font_size

  box_w = 0
  for item in items:
    w, h = font.size (str (item))
    box_w = max (box_w, w)
  box_w += 2 * hmargin
  box_rect = pygame.Rect ((0, 0), (box_w, font_h * len (items) + 2 * vmargin))

  box = pygame.surface.Surface (box_rect.size)
  box.fill (bg_colour)
  pygame.draw.rect (box, fg_colour, box_rect, border_w)
  y = vmargin
  for item in items:
    text = font.render (str (item), 1, fg_colour)
    box.blit (text, (hmargin, y))
    y += font_h

  box_rect = pygame.Rect (
    ((screen.get_width () - box_rect.width) / 2, (screen.get_height () - box_rect.height) / 2),
    box_rect.size
  )

  #
  # Save a copy of the area covered by
  #  the listbox
  #
  surface_covered = pygame.Surface (box_rect.size)
  surface_covered.blit (screen, (0, 0), box_rect)

  old_selection = 0
  current_selection = 0
  needs_refresh = 1
  while 1:
    if needs_refresh:
      #
      # Reset the previous selection
      #
      rect = pygame.Rect (hmargin, vmargin + old_selection * font_h, box_rect.width - 2 * hmargin, font_h)
      pygame.draw.rect (box, bg_colour, rect)
      text = font.render (str (items[old_selection]), 1, fg_colour)
      box.blit (text, rect)
      
      #
      # Draw the new selection
      #
      rect = pygame.Rect (hmargin, vmargin + current_selection * font_h, box_rect.width - 2 * hmargin, font_h)
      pygame.draw.rect (box, selection_colour, rect)
      text = font.render (str (items[current_selection]), 1, bg_colour)
      box.blit (text, rect)

      #
      # Update the main display
      #
      screen.blit (box, box_rect)
      pygame.display.update ([box_rect])
      needs_refresh = 0

    #
    # Allow user control:
    #  Up / Down arrows move one item at a time
    #  Home / End move to top or bottom
    #  Return / Enter return selection
    #  Escape returns no selection
    #
    key_pressed = get_key ()
    old_selection = current_selection
    if key_pressed == K_DOWN:
      current_selection = (current_selection + 1) % len (items)
      needs_refresh = 1
    elif key_pressed == K_UP:
      current_selection = (current_selection - 1) % len (items)
      needs_refresh = 1
    elif key_pressed == K_HOME:
      current_selection = 0
      needs_refresh = 1
    elif key_pressed == K_END:
      current_selection = len (items) - 1
      needs_refresh = 1
    elif key_pressed in (K_KP_ENTER, K_RETURN):
      selection = current_selection
      break
    elif key_pressed == K_ESCAPE:
      selection = None
      break

  #
  # Restore the area covered by the listbox
  #
  screen.blit (surface_covered, box_rect)
  pygame.display.update ([box_rect])
  return selection

def textbox (
  screen,
  lines,
  font_name=DEFAULT_FONT_NAME,
  font_size=DEFAULT_FONT_SIZE,
  fg_colour=DEFAULT_FG_COLOUR,
  bg_colour=DEFAULT_BG_COLOUR,
  border_w=DEFAULT_BORDER_W,
  hmargin=DEFAULT_HMARGIN,
  vmargin=DEFAULT_VMARGIN,
  position=None,
  auto_reposition=1
):
  hmargin += border_w
  vmargin += border_w

  font = pygame.font.Font (font_name, font_size)
  font_h = font_size

  box_w = 0
  for line in lines:
    w, h = font.size (str (line))
    box_w = max (box_w, w)
  box_w += 2 * hmargin
  box_rect = pygame.Rect ((0, 0), (box_w, font_h * len (lines) + 2 * vmargin))
    
  box = pygame.surface.Surface (box_rect.size)
  box.fill (bg_colour)
  pygame.draw.rect (box, fg_colour, box_rect, border_w)
  y = vmargin
  for line in lines:
    text = font.render (str (line), 1, fg_colour)
    box.blit (text, (hmargin, y))
    y += font_h

  screen_w, screen_h = screen.get_size ()
  if position:
    x, y = position
    #
    # If the box would go off the edge of
    #  the display, try to reposition
    #
    if auto_reposition:
      if x + box_rect.width > screen_w:
        x -= box_rect.width
      if y + box_rect.height > screen_h:
        y -= box_rect.height
  else:
    x, y = ((screen_w - box_rect.width) / 2, (screen_h - box_rect.height) / 2)

  box_rect = pygame.Rect (
    (x, y),
    box_rect.size
  )

  #
  # Copy what's there now and replace
  #  it with the text box
  #
  surface_covered = pygame.Surface (box_rect.size)
  surface_covered.blit (screen, (0, 0), box_rect)
  screen.blit (box, box_rect)
  pygame.display.update ([box_rect])

  return surface_covered, box_rect

if __name__ == '__main__':
  pygame.init ()
  screen = pygame.display.set_mode ((800,600))
  words = "Never Eat Shredded Wheat".split ()
  selection = listbox (screen, words)
  if selection is None:
    print "Cancelled"
  else:
    print words[selection]

