import os, sys
import itertools
import string
import struct

import win32com.client
import pywintypes
import pythoncom

class x_xllib (Exception):
  pass

def signed_to_unsigned (signed):
  """Convert a (possibly signed) long to unsigned hex"""
  unsigned, = struct.unpack ("L", struct.pack ("l", signed))
  return unsigned

def handle_com_error (err=None):
  if err is None:
    _, err, _ = sys.exc_info ()
  hresult_code, hresult_name, additional_info, parameter_in_error = err.args
  hresult_code = signed_to_unsigned (hresult_code)
  exception_string = ["%s - %s" % (hex (hresult_code), hresult_name)]
  scode = None
  if additional_info:
    wcode, source_of_error, error_description, whlp_file, whlp_context, scode = additional_info
    scode = signed_to_unsigned (scode)
    exception_string.append ("  Error in: %s" % source_of_error)
    exception_string.append ("  %s - %s" % (hex (scode), (error_description or "").strip ()))
  raise x_xllib (exception_string)

def wrapped (function, *args, **kwargs):
  try:
    return function (*args, **kwargs)
  except pywintypes.com_error:
    handle_com_error ()

def mangle_sheet_name (sheet_name):
  "Sheet names cannot be longer than about two dozen chars, and cannot contain various punctuation marks."
  return u" ".join (sheet_name.encode ("latin-1").translate (string.maketrans (chr (0), chr (255)), "':\\/?*[]\n").strip ().split (" "))[:25]

xlWBATWorksheet = -4167
xlWorksheet = -4167
xlLandscape = 2

def xl (spreadsheet, data_iterator):
  """xl - put a dataset to a spreadsheet

  Parameters:
    spreadsheet - full path to a spreadsheet
    an iterator which will supply [(Sheet Name, [Column Names], [Rows]), ...]
  """
  ROWSET_SIZE = 1000

  wrapped (pythoncom.CoInitialize)
  xl = wrapped (win32com.client.DispatchEx, "Excel.Application")
  xl.DisplayAlerts = 0
  try:
    #
    # Create a new workbook with a single sheet
    #
    wb = wrapped (xl.Workbooks.Add, xlWBATWorksheet)
    original_sheet = wb.ActiveSheet

    for n_sheet, (sheet_name, headers, rowset) in enumerate (data_iterator):
      rowset = list (rowset)
      ws = wrapped (wb.Worksheets.Add, None, wrapped (wb.Worksheets, wb.Worksheets.Count), 1, xlWorksheet)
      #
      # Pull the headers and the data from the cursor. Add the headers to the first
      #  row and the data to the rest of the sheet and resize the columns to fit.
      #
      if sheet_name:
        sheet_name = mangle_sheet_name (sheet_name)
      else:
        sheet_name = "Sheet %d" % n_sheet

      yield ("%s..." % sheet_name)
      n_cols = len (headers)
      wrapped (ws.Range, ws.Cells (1, 1), ws.Cells (1, n_cols)).Value = headers
      yield ("%s...headers" % sheet_name)
      wrapped (ws.Range, ws.Cells (1, 1), ws.Cells (1, n_cols)).Font.Bold = 1
      yield ("%s...rows" % sheet_name)
      ws.Range ("A2").Select ()
      xl.ActiveWindow.FreezePanes = pywintypes.TRUE

      n_rows = len (rowset)
      n_rowsets, n_rows_over = divmod (n_rows, ROWSET_SIZE)
      for n_rowset in range (n_rowsets):
        yield ("%s: %d / %d rows" % (sheet_name, n_rowset * ROWSET_SIZE, n_rows))
        n_data_row = n_rowset * ROWSET_SIZE
        n_row = 2 + n_data_row
        wrapped (ws.Range, ws.Cells (n_row, 1), ws.Cells (n_row + ROWSET_SIZE - 1, n_cols)).Value = rowset[n_data_row:n_data_row + ROWSET_SIZE]
      n_data_row = (n_rowsets * ROWSET_SIZE)
      n_row = 2 + n_data_row
      wrapped (ws.Range, ws.Cells (n_row, 1), ws.Cells (n_row + n_rows_over - 1, n_cols)).Value = rowset[n_data_row:n_data_row + n_rows_over]

      yield ("%s...autofit" % sheet_name)
      wrapped (ws.Range, ws.Cells (1, 1), ws.Cells (1 + n_rows, n_cols)).EntireColumn.AutoFit ()

      yield ("%s...print setup" % sheet_name)
      ws.PageSetup.PrintTitleRows = "$1:$1"

      yield ("%s...landscape" % sheet_name)
      ws.PageSetup.Orientation = xlLandscape

      yield ("%s...one page wide" % sheet_name)
      ws.PageSetup.Zoom = 75
      ws.PageSetup.FitToPagesWide = 1
      ws.PageSetup.FitToPagesTall = pywintypes.FALSE

      yield ("%s...sheet name" % sheet_name)
      ws.Name = sheet_name

    original_sheet.Delete ()

    yield ("%s...saving" % spreadsheet)
    wrapped (wb.SaveAs, Filename=spreadsheet)
    wrapped (wb.Close)
    wrapped (xl.Quit)

  #
  # Whether success or failure, tidy up by removing
  #  the Excel COM object as much as possible.
  #
  finally:
    try:
      xl.Quit ()
    except:
      pass
    xl = None
    del xl
