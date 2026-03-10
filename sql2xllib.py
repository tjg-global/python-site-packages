from __future__ import print_function
import win32com.client
from win32com.client import DispatchEx
import win32com
import pywintypes

import os, sys
import string
import re

xlWBATWorksheet = -4167
xlLandscape = 2
xlPortrait = 1
xlCellValue = 1
xlGreater = 5
xlLess = 6
xlEqual = 3

class x_sql2xllib (Exception): pass

def signed_to_unsigned (signed):
  """Convert a (possibly signed) long to unsigned hex"""
  unsigned, = struct.unpack ("L", struct.pack ("l", signed))
  return unsigned

def handle_com_error (err=None):
  """Convenience wrapper for displaying all manner of COM errors.
  Raises a :exc:`x_wmi` exception with more useful information attached

  :param err: The structure attached to a `pywintypes.com_error`
  """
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
  raise x_sql2xllib (com_error=err)


#
# Do enough to make sure the genpy is generated
#
try:
  win32com.client.gencache.EnsureDispatch ("Excel.Application")
except:
  print("Some problem ensuring dispatch")

def mangle_sheet_name (sheet_name):
  "Sheet names cannot be longer than about two dozen chars, and cannot contain various punctuation marks."
  sheet_name = sheet_name.encode("mbcs")
  return " ".join (sheet_name.translate (string.maketrans (chr (0), chr (255)), "':\\/?*[]\n").strip ().split (" "))[:25]

def embed_image(cell):
    """Replace an image address with an image in the cell
    """
    image_path = cell.Value
    width_ratio = cell.ColumnWidth / cell.Width
    height_ratio = cell.RowHeight / cell.Height
    if not image_path:
        return
    if not os.path.exists(image_path):
        return
    pic = cell.Worksheet.Pictures().Insert(image_path)
    pic.ShapeRange.LockAspectRatio = True
    if pic.Width > pic.Height:
        pic.Width = 360
    else:
        pic.Height = 360
    pic.Left = 5 + cell.Left
    pic.Top = 5 + cell.Top
    cell.ColumnWidth = 10 + (pic.Width * width_ratio)
    cell.RowHeight = 10 + (pic.Height * height_ratio)
    cell.Value = ""

def _2xl (cursor, spreadsheet, sheet_names=0, styles=0, traffic_lights=0, landscape=0, one_page_wide=0, description=""):
  """_2xl - put a cursor output set to a spreadsheet, optionally applying traffic light formatting

  Parameters:
    cursor - an open cursor
    spreadsheet - full path to a spreadsheet
    sheet_names - each data resultset is preceded by a one-row resultset containing the sheet name
    traffic_lights - whether or not to decorate numeric data according to its value
  """
  from win32api import RGB

  ROWSET_SIZE = 1000

  xl = DispatchEx ("Excel.Application")
  xl.DisplayAlerts = 0
  try:
    #
    # Create a new workbook with a single sheet
    #
    wb = xl.Workbooks.Add (xlWBATWorksheet)
    if description:
      wb.BuiltinDocumentProperties ("Comments").Value = description
    ws = wb.ActiveSheet

    while 1:
      #
      # Pull the headers and the data from the cursor. Add the headers to the first
      #  row and the data to the rest of the sheet and resize the columns to fit.
      #
      (sheet_name, styleset, rowset, headers, more_to_come) = cursor_data (cursor, sheet_names, styles)
      if sheet_name: sheet_name = mangle_sheet_name (sheet_name)

      yield ("%s..." % sheet_name)
      if headers:
        yield "%s...headers" % sheet_name
        n_cols = len(headers)
        n_rows = len(rowset)
        ws.Range(ws.Cells(1, 1), ws.Cells(1, n_cols)).Value = [header[0] for header in headers]
        ws.Range(ws.Cells(1, 1), ws.Cells(1, n_cols)).Font.Bold = 1

        yield "%s...rows" % sheet_name
        n_rowsets, n_rows_over = divmod(n_rows, ROWSET_SIZE)

        #
        # Apply data in batches
        #
        for n_rowset in range(n_rowsets):
          yield "%s: %d / %d rows" % (sheet_name, n_rowset * ROWSET_SIZE, n_rows)
          n_data_row = n_rowset * ROWSET_SIZE
          n_row = 2 + n_data_row
          ws.Range(ws.Cells(n_row, 1), ws.Cells(n_row + ROWSET_SIZE - 1, n_cols)).Value = rowset[n_data_row:n_data_row + ROWSET_SIZE]

        #
        # Apply leftovers after final batch
        #
        n_data_row = (n_rowsets * ROWSET_SIZE)
        n_row = 2 + n_data_row
        ws.Range (ws.Cells (n_row, 1), ws.Cells (n_row + n_rows_over - 1, n_cols)).Value = rowset[n_data_row:n_data_row + n_rows_over]

        yield ("%s...formatting" % sheet_name)
        ws.Range(ws.Cells (1, 1), ws.Cells(1 + n_rows, n_cols)).EntireColumn.AutoFit ()
        ws.PageSetup.PrintTitleRows = "$1:$1"
        if one_page_wide:
          #~ ws.PageSetup.Zoom = 75 # pywintypes.FALSE
          ws.PageSetup.FitToPagesWide = 1
          ws.PageSetup.FitToPagesTall = pywintypes.FALSE

        yield "Styles: " + str(styleset)
        for i_style in range(len(styleset)):
          style = styleset[i_style]
          if style:
            style_range = ws.Range(ws.Cells(2, 1 + i_style), ws.Cells(1 + n_rows, 1 + i_style))
            if style == "hyperlink":
                for cell in style_range:
                  ws.Hyperlinks.Add(Anchor=cell, Address=cell.Formula)
            elif style == "image":
                for cell in style_range:
                    embed_image(cell)
            else:
              style_range.Style = wb.Styles(style)

        if sheet_name:
          yield ("%s...sheet name" % sheet_name)
          ws.Name = sheet_name

        #
        # If traffic lights have been requested, highlight positive numerics
        #  as green, negatives as red, zero as white.
        #
        # Datatypes:
        #   bit 50, int 56, smallint 52, tinyint 48, decimal 62,
        #   numeric 62, money 60, smallmoney 60, float 62, real 59,
        #   datetime 61, smalldatetime 61, char 47, varchar 47
        # FOR each column LOOP
        #   IF column is numeric data THEN
        #     Apply traffic lights
        #   END IF
        # END LOOP
        #
        if traffic_lights:
          yield ("%s...traffic lights" % sheet_name)
          for col in range (n_cols):
            if headers[col][1] in (50, 56, 52, 48, 62, 60, 59):
              r = ws.Range (ws.Cells (2, 1 + col), ws.Cells (1 + n_rows, 1 + col))
              r.FormatConditions.Add (xlCellValue, xlGreater, 0).Interior.Color = RGB (0, 255, 0) # green
              r.FormatConditions.Add (xlCellValue, xlLess, 0).Interior.Color = RGB (255, 0, 0) # red
              r.FormatConditions.Add (xlCellValue, xlEqual, 0).Interior.Color = RGB (255, 255, 255) # white

      #
      # If the cursor data indicated that there was another
      #  rowset to process, add another sheet and continue.
      #
      if more_to_come:
        yield ("%s...more to come" % sheet_name)
        ws = wb.Worksheets.Add (None, wb.Worksheets (wb.Worksheets.Count), 1, xlWBATWorksheet)
      else:
        break

    yield ("%s...saving" % spreadsheet)
    wb.SaveAs (Filename=spreadsheet)
    wb.Close ()
    xl.Quit ()

  #
  # Whether success or failure, tidy up by removing
  #  the Excel COM object as much as possible.
  #
  finally:
    try: xl.Quit ()
    except: pass
    xl = None
    del xl

def munge_item(item):
    #
    # If it's a string, make sure to return it with a ' prefix
    # to nudge Excel into treating it as text even if it looks
    # like a number. Don't do this if it looks like a date as
    # this will have the opposite effect...
    #
    if isinstance(item, (str, unicode)):
        if item.startswith("'"):
            return item
        elif item.startswith(r"\\"):
            return item
        elif re.match(r"\d{1,2}-(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)-\d{4}", item, flags=re.IGNORECASE):
            return item
        elif re.match(r"\d{4}-\d{2}-\d{2} \d\d\:\d\d\:\d\d", item):
            return item
        elif re.match(r"\d{2}/\d{2}/\d{4}", item):
            return item
        else:
            return "'" + item.strip()
    else:
        return item


def cursor_data (cursor, sheet_names=0, styles=0):
  """cursor_data - return the current data for this cursor and whether any more is expected

  Parameters:
    cursor - an open cursor
    sheet_names - is each data set preceded by a one-line rowset containing the sheet name?
    styles - is each data set preceded by a one-line rowset containing the style names?

  Returns:
    (sheet_name, styles, rowset, headers, more_data?)
    If not enough data, default is (None, [], [], [], None)

  Notes:
    This is intended to be used as a callback from _2xl.
    Since some of the results could be None due to DML statements, ignore them;
     they are characterised by having no description (because no returnable values).
  """
  sheet_name = None
  styleset = []
  rowset = []
  headers = []
  more_data = 1

  # Skip over non-DQL
  while more_data and not cursor.description:
    more_data = cursor.nextset ()

  # Fetch sheet name as single-line query
  if more_data and sheet_names:
    sheet_name = cursor.fetchone ()[0]
    more_data = cursor.nextset ()

  # Skip over non-DQL
  while more_data and not cursor.description:
    more_data = cursor.nextset ()

  if more_data:
    rowset = cursor.fetchall ()
    headers = [i[0:2] for i in cursor.description]

    if headers[0][0] == '#styles':
      styleset = rowset[0][1:]
      more_data = cursor.nextset ()
      while more_data and not cursor.description:
        more_data = cursor.nextset ()

      if more_data:
        rowset = cursor.fetchall ()
        headers = [i[0:2] for i in cursor.description]
        more_data = cursor.nextset ()
      else:
        raise x_sql2xllib ("No data after styles")
    else:
      more_data = cursor.nextset ()

  munged_rowset = []
  for row in rowset:
      munged_rowset.append([munge_item(i) for i in row])

  return (sheet_name, styleset, munged_rowset, headers, more_data)

def query2xl (db, query, spreadsheet, sheet_names=0, styles=0, traffic_lights=0, landscape=0, one_page_wide=0, description=""):
  """query2xl - Convert the output from a query to a spreadsheet

  Parameters:
    db - open MSSQL database connection
    query - name of a query against the database
    spreadsheet - full path to the output spreadsheet

  Notes:
    The cursor description resulting from executing the query
    will be used as the header row of the spreadsheet and highlighted in bold.
    The whole spreadsheet will be have its column widths autofitted.
  """
  query = query.replace ("GO\n", "--GO\n")

  q = db.cursor ()
  q.execute ("SET ANSI_WARNINGS ON")
  q.execute ("SET ANSI_NULLS ON")
  q.execute (query)
  for info in _2xl (q, spreadsheet, sheet_names, styles, traffic_lights, landscape, one_page_wide, description):
    yield info
  q.close ()

def table2xl (db, table, spreadsheet=None, traffic_lights=0):
  """table2xl - Convert the contents of a table to a spreadsheet

  Parameters:
    db - open MSSQL database connection
    table - name of a table or view in the database
    spreadsheet - full path to the output spreadsheet

  Notes:
    The table/view will be queried using SELECT * FROM <table> and
    the description of this cursor will form the header row.
  """
  if spreadsheet is None:
    spreadsheet = "%s.xls" % (table,)
  for info in query2xl (db, "SELECT '%s'\nSELECT * FROM %s" % (table, table,), spreadsheet, 1, 0, traffic_lights):
    yield info

def sp2xl (db, stored_procedure, spreadsheet, sheet_names=0, traffic_lights=0):
  """sql2xl - Convert the output from a stored procedure to a spreadsheet

  Parameters:
    db - open MSSQL database connection
    stored_procedure - name of a stored procedure in the database
    spreadsheet - full path to the output spreadsheet

  Notes:
    The stored procedure is expected to return a cursor. The cursor description
    will be used as the header row of the spreadsheet and highlighted in bold.
    The whole spreadsheet will be have its column widths autofitted.
  """
  for info in query2xl (db, stored_procedure, spreadsheet, sheet_names, 0, traffic_lights):
    yield info

def script2xl (db, script, spreadsheet, sheet_names=0, styles=0, traffic_lights=0, landscape=0, one_page_wide=0):
  """script2xl - Convert the output(s) from a script to a spreadsheet

  Parameters:
    db - open MSSQL database connection
    script - name of a script file (typically foo.sql)
    spreadsheet - full path to the output spreadsheet

  Notes:
    The cursor description resulting from executing the query
    will be used as the header row of the spreadsheet and highlighted in bold.
    The whole spreadsheet will be have its column widths autofitted.
  """
  for info in query2xl (db, open (script).read (), spreadsheet, sheet_names, styles, traffic_lights, landscape, one_page_wide):
    yield info
