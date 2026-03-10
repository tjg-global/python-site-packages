from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.lib.colors import white, black, HexColor

class layout_definition:
  pass

class style_definition:
  pass

class pdf_document:
  """pdf_document - a top-down view of a PDF document
  """

  def __init__ (self, name, layout):
    self._name = name
    self._layout = layout
    self._layout.vheader = self._layout.vfooter = 0
    # set tabs at half-inch intervals
    self._canvas = canvas.Canvas (filename=name, pagesize=(layout.width, layout.height), bottomup=1)
    self._styles = {}
    self._style_stack = []
    self.add_style ("default", ("Courier", 10, 0))
    self.use_style ("default")

    self._x = self._y = None

    self._header = self._footer = None
    # The header and footer styles can be overridden
    self.add_style ("header", ("Helvetica-Bold", 10, 0))
    self.add_style ("footer", ("Helvetica", 10))

    self._page = 0    

  def close (self, allow_retries=0):
    if allow_retries:
      succeeded = 0
      while not succeeded:
        try:
          self._canvas.save ()
        except IOError:
          raw_input ("Couldn't save. Press enter to retry...")
        else:
          succeeded = 1

    else:
      self._canvas.save ()

    self._canvas = None

  #
  # Return pointers to internal data:
  #   layout
  #   canvas
  #   cursor
  #   page number
  #
  def layout (self):
    return self._layout

  def canvas (self):
    return self._canvas

  def x (self):
    "x - return the current y cursor"
    return self._x - self._layout.lmargin

  def y (self):
    "y - return a top down view of the current y cursor"
    l = self._layout
    return l.height - (l.tmargin + l.vheader + l.vfooter + l.bmargin) - self._y

  def cursor (self):
    return (self.x (), self.y ())

  def page (self):
    return self._page

  #
  # Bookmarks / Outlines
  #
  def set_bookmark (self, name):
    self._canvas.bookmarkPage (name)

  def add_index (self, title, bookmark_name, level=0, closed=0):
    self._canvas.addOutlineEntry (title, bookmark_name, level, closed)
  
  #
  # Maintain list of styles:
  #   add_style
  #   remove_style
  #   use_style
  #
  def add_style (self, style_name, style):
    self._styles[style_name.upper ()] = style_definition ()
    s = self._styles[style_name.upper ()]
    s.font_name = style[0]
    s.font_size = style[1]
    s.leading = s.font_size * 1.2
    if len (style) > 2:
      s.space_after = style[2]
    else:
      s.space_after = 0

  def remove_style (self, style_name):
    if self._styles.has_key (style_name.upper ()):
      del self._styles[style_name.upper ()]

  def use_style (self, style_name):
    self._current_style_name = style_name.upper ()
    self._current_style = self._style (self._current_style_name)
    self._canvas.setFont (self._current_style.font_name, self._current_style.font_size)

  def push_style (self):
    self._style_stack.append (self._current_style_name)

  def pop_style (self):
    return self._style_stack.pop ()

  def style (self):
    return self._current_style
  
  def _style (self, style_name):
    return self._styles[style_name.upper ()]

  #
  # The following routines are wrappers round the
  #   underlying canvas object:
  #   stringWidth
  #
  def stringWidth (self, text, encoding=None):
    return self._canvas.stringWidth (text, self._current_style.font_name, self._current_style.font_size, encoding)
  
  def textOut (self, text):
    "textout - print a string at the current cursor position, throwing a page if necessary"
    if self._y < self._layout.bmargin + self._layout.vfooter + self._layout.vgutter:
      old_x = self.x ()
      self.next_page ()
      self.go (x=old_x, y=self._layout.vgutter)

    self._canvas.drawString (self._x, self._y, text)
    self._x += self.stringWidth (text)

  def textLine (self, text=''):
    "textLine - use textOut to print a string and then throw a line"
    self.textOut (text)
    self.go (x=0)
    self.tab (dy=self._current_style.leading)

  def print_text (self, text, wrap=0, hanging_indent=0):
    "print_text - use textOut to write text from the current position, wrapping words where necessary"
    for word in text.split ():
      w = self.stringWidth (word)
      if self._x + w > (self._layout.width - self._layout.rmargin):
        self.textLine ()
        self.tab (dx=hanging_indent)
      self.textOut (word + " ")

  def _td2bu (self, y):
    "_td2bu - top-down to bottom-up coordinate conversion"
    l = self._layout
    return l.height - (l.tmargin + l.vheader + y)

  def go (self, x=None, y=None):
    """go - move the cursor to an absolute offset from the margins
    NB This will treat the co-ords as top-down while the page is bottom up
    """
    if x <> None:
      self._x = self._layout.lmargin + x
    if y <> None:
      # convert the y to bottom up and then allow for the fact that
      #   the character cell is drawn from the bottom-left corner
      self._y = self._td2bu (y) - self._current_style.leading

  def tab (self, dx=None, dy=None):
    "tab - move the cursor a relative distance"
    self._x += dx or 0
    self._y -= dy or 0

  #
  # Page concepts: each canvas can have several pages,
  #   each of which has one text object.
  #
  #   start_page
  #   end_page
  #   next_page - syntactic sugar for end_page; start_page
  #
  def start_page (self):
    "start_page - set up a new page, increase the page count, and write headers and footers if defined"
    self._page += 1

    if self._header and self._layout.vheader:
      self.draw_header ()
    if self._footer and self._layout.vfooter:
      self.draw_footer ()

    self.go (x=0, y=0)

  def end_page (self):
    "end_page - close all activity on a page"
    self._canvas.showPage ()    

  def next_page (self):
    "next_page - a shortcut for an end_page-start_page pair"
    self.push_style ()
    self.end_page ()
    self.start_page ()
    self.use_style (self.pop_style ())

  #
  # Header and footer functions
  #
  def set_header (self, header_text, header_colour=None):
    """set_header - define the three-part header text
    header text is expected to be a 3-tuple containing left, middle and right
    eg ("Database description", None, table_name)
    header colour is the colour of the background strip; the text is
     always white.

    %p is treated specially as page number
    """
    self._header = header_text
    self._header_colour = header_colour
    # Arbitrarily assign a header height of twice the font size
    self._layout.vheader = 2 * self._style ("header").font_size

  def set_footer (self, footer_text):
    """set_footer - define the three-part footer text
    footer text is expected to be a 3-tuple containing left, middle and right
    eg ("Database description", None, table_name)

    %p is treated specially as page number
    """
    self._footer = footer_text
    # Arbitrarily assign a footer height of twice the font size
    self._layout.vfooter = 2 * self._style ("footer").font_size
    
  def draw_header (self):
    layout = self._layout
    # Present the header as a black panel with white writing inside. The
    #  panel is the full width of the margins, but is slightly smaller than
    #  the space allocated to the header (in fact a quarter of the font size
    #  smaller); this is because the first line of body text will appear
    #  immediately below the header panel.
    self._canvas.setFillColor (self._header_colour or black); self._canvas.setStrokeColor (self._header_colour or black)
    self._canvas.rect (
      layout.lmargin,
      layout.height - layout.tmargin - layout.vheader + self._style ("header").font_size / 4,
      layout.width - layout.lmargin - layout.rmargin,
      layout.vheader - self._style ("header").font_size / 4,
      1, 1
    )
    self._canvas.setFillColor (white); self._canvas.setStrokeColor (white)
    y = layout.height - (layout.tmargin + layout.vheader) + ((layout.vheader - self._current_style.font_size) / 2)

    self.push_style ()
    self.use_style ("header")
    (l, m, r) = [i.replace ("%p", str (self.page ())) for i in self._header]
    if l: self._canvas.drawString (layout.lmargin, y, l)
    # really need to recalculate centring based on margins rather than width
    if m: self._canvas.drawCentredString (layout.width / 2, y, m)
    if r: self._canvas.drawRightString (layout.width - layout.rmargin - layout.hgutter, y, r)
    self._canvas.setFillColor (black); self._canvas.setStrokeColor (black)
    self.use_style (self.pop_style ())

  def draw_footer (self):      
    layout = self._layout
    # Present the footer as text in the "footer" style with a single black
    #  line overhead.
    self._canvas.setFillColor (black); self._canvas.setStrokeColor (black)
    self._canvas.line (layout.lmargin, layout.bmargin + layout.vfooter, layout.width - layout.rmargin, layout.bmargin + layout.vfooter)

    self.push_style ()
    self.use_style ("footer")
    (l, m, r) = [i.replace ("%p", str (self.page ())) for i in self._footer]
    if l: self._canvas.drawString (layout.lmargin, layout.bmargin, l)
    if m: self._canvas.drawCentredString (layout.width / 2, layout.bmargin, m)
    if r: self._canvas.drawRightString (layout.width - layout.rmargin, layout.bmargin, r)
    self.use_style (self.pop_style ())
    
  def _dump (self):
    "dump - write current x & y to stdout"
    print ("_x = %d, _y = %d" % (self._x, self._y))

