import tempfile

import win32api
import win32ui
import win32gui
import win32con
import win32print
from PIL import Image, ImageWin

def default_printer ():
  return win32print.GetDefaultPrinter ()

def printers ():
  """Return a list of the available printer names,
   ordered alphabetically, but with the default
   printer first
  """
  default_printer_name = default_printer ()
  printers = []
  for handle, info, name, unknown in win32print.EnumPrinters (win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS, ""):
    printers.append ((name <> default_printer_name, name))
  printers.sort ()
  return [printer[1] for printer in printers]

def print_document (document_name):
  win32api.ShellExecute (
    0,
    "print",
    document_name,
    None,
    ".",
    0
  )

def print_raw (filename, printer_name=None):
  printer_name = printer_name or default_printer ()
  hPrinter = win32print.OpenPrinter (printer_name)
  try:
    hJob = win32print.StartDocPrinter (hPrinter, 1, (filename, None, "RAW"))
    try:
      win32print.WritePrinter (hPrinter, open (filename, "rb").read ())
    finally:
      win32print.EndDocPrinter (hPrinter)
  finally:
    win32print.ClosePrinter (hPrinter)

#
# Constants for GetDeviceCaps 
#
#
# HORZRES / VERTRES = printable area
#
HORZRES = 8
VERTRES = 10
#
# LOGPIXELS = dots per inch
#
LOGPIXELSX = 88
LOGPIXELSY = 90
#
# PHYSICALWIDTH/HEIGHT = total area
#
PHYSICALWIDTH = 110
PHYSICALHEIGHT = 111
#
# PHYSICALOFFSETX/Y = left / top margin
#
PHYSICALOFFSETX = 112
PHYSICALOFFSETY = 113

def print_bmpfile (
  file_name,
  printer_name=None,
  document_name="",
  callback=None
):
  """print_bmpfile - take a file which PIL can read and send
   it to a (optionally named) printer with an optional
   document name, which will show on the printer queue.
   If no printer is specified, the default is used.
   If no document name is given, the file name is used
   If a callback is given, call it with progress information
  """
  printer_name = printer_name or win32print.GetDefaultPrinter ()
  if callback: callback ("Printing to " + printer_name)
  
  #
  # Find the printer resolution to scale to
  #
  hDC = win32ui.CreateDC ()
  hDC.CreatePrinterDC (printer_name or win32print.GetDefaultPrinter ())
  printable_area = hDC.GetDeviceCaps (HORZRES), hDC.GetDeviceCaps (VERTRES)
  printer_size = hDC.GetDeviceCaps (PHYSICALWIDTH), hDC.GetDeviceCaps (PHYSICALHEIGHT)
  printer_margins = hDC.GetDeviceCaps (PHYSICALOFFSETX), hDC.GetDeviceCaps (PHYSICALOFFSETY)

  #
  # Open the bitmap and rotate because we know it's
  #  really landscape
  #
  bmp = Image.open (file_name)
  bmp = bmp.rotate (90)

  #
  # Resize the image to fit the page but not to overflow
  #
  ratios = [1.0 * printable_area[0] / bmp.size[0], 1.0 * printable_area[1] / bmp.size[1]]
  scale = min (ratios)

  #
  # Create the printer document and send the page
  #
  hDC.StartDoc (document_name or file_name)
  hDC.StartPage ()

  dib = ImageWin.Dib (bmp)
  scaled_size = tuple ([scale * i for i in bmp.size])
  x = (printer_size[0] - scaled_size[0]) / 2
  y = (printer_size[1] - scaled_size[1]) / 2
  dib.draw (hDC.GetHandleOutput (), (x, y) + scaled_size)

  hDC.EndPage ()
  hDC.EndDoc ()

  if callback: callback ("Finished printing")

def pdf_print (file_name):
  """pdf_print - quick and dirty image printing using PDF
  file_name is the name of an image which PIL can read. A
   temporary PDF will be generated containing only the image
   in A3 landscape, and will be printed via Acrobat Reader.
  """
  temp_pdf = tempfile.mktemp (".pdf")
  pdf = Canvas (temp_pdf, pagesize=landscape (A3))
  pdf.drawImage (Image.open (file_name), 0.5 * inch, 0.5 * inch)
  pdf.showPage ()
  pdf.save ()
  print_document (temp_pdf)
  #h, exe = win32api.FindExecutable (temp_pdf)
  #win32api.ShellExecute (0, None, '"%s"' % exe, '/p "%s"' % temp_pdf, ".", 1)

