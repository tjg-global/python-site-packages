import mssql
import MSSQL
import mx.ODBC.Windows as odbc
from pdf import layout_definition, style_definition, pdf_document, A4, inch, HexColor
import os, sys
import pcode
import creosote
import win32file
import win32con
import pywintypes

global \
  X_TABLE_NAME, \
  X_COLUMN_NAME, \
  X_IS_NULLABLE, \
  X_DATA_TYPE, \
  X_CHARACTER_MAXIMUM_LENGTH, \
  X_NUMERIC_PRECISION, \
  X_NUMERIC_SCALE, \
  X_DATETIME_PRECISION

X_TABLE_NAME = 0 # was 2
X_COLUMN_NAME =1 # was 3
X_IS_NULLABLE = 2 # was 6
X_DATA_TYPE = 3 # was 7
X_CHARACTER_MAXIMUM_LENGTH = 4 # was 8
#X_NUMERIC_PRECISION = 10
#X_NUMERIC_SCALE=12
#X_DATETIME_PRECISION = 13

DATABASES = mssql.DATABASES
x = {
  "LIVE" : ("TDI_NT7", "TDI"),
  "TEST" : ("TDI_NT8", "TEST"),
  "DEV" : ("VODEV1", "DEV"),
  "HEAT" : ("VOBDC1", "Heat"),
  "PLAT" : ("VOPLAT", "TDILive"),
  "SurfCtrl" : ("VOBDC1", "SCWebFilter")
}


def table_info (db, table_type, table_schema, table_name, tables_referenced_by_this, tables_referencing_this):
  #
  # Pick out useful information from each column; qtynnn columns are ignored at this point (cf below)
  #
  q = db.cursor ()
  q.execute ("SELECT TABLE_NAME, COLUMN_NAME, IS_NULLABLE, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = '%s' AND TABLE_NAME = '%s' AND COLUMN_NAME NOT LIKE 'qty___' ORDER BY ORDINAL_POSITION" % (table_schema, table_name))
  cols = q.fetchall ()

  #
  # This is a fudge for the CAS system where many fact tables are denormalised and contain over a hundred
  #  columns of the form qtynnn, representing a number of bookings in that period. Just to confuse matters,
  #  some tables have just one column of this sort (typically called qty001 or qty01).
  # Pick out useful information for any qtynnn columns.
  # If there is only one, just add it to the list as normal.
  # If there is more than one, list the first and the last only.
  #
  q.execute ("SELECT TABLE_NAME, COLUMN_NAME, IS_NULLABLE, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = '%s' AND TABLE_NAME = '%s' AND COLUMN_NAME LIKE 'qty___' ORDER BY COLUMN_NAME" % (table_schema, table_name))
  qty_cols = q.fetchall ()
  if len (qty_cols) == 1:
    cols.extend (qty_cols)
  elif len (qty_cols) > 1:
    q0 = qty_cols[0]
    qn = qty_cols[-1]
    cols.append ((q0[X_TABLE_NAME], "%s..%s" % (q0[X_COLUMN_NAME], qn[X_COLUMN_NAME]), q0[X_IS_NULLABLE], q0[X_DATA_TYPE], q0[X_CHARACTER_MAXIMUM_LENGTH]))

  if table_type == "view":
    ordered_keys = []
    indexes = []
    triggers = []
    referenced_by_this = []
    references_this = []

  else:
    # Pull primary keys using system stored procedure
    q.execute ("sp_pkeys @table_name='%s', @table_owner='%s'" % (table_name, table_schema))
    # extract the column name and its order in the key
    keys = [k[3:5] for k in q.fetchall ()]
    # keys is now a list of tuples containing
    #  (column name, order in key) such as [('name', 2), ('id', 1)]
    ordered_keys = [None for k in keys]
    for (col, ord) in keys:
      ordered_keys[ord - 1] = col
    # ordered keys is now a list of key columns in the
    #  right order, such as ['id', 'name']

    # pull indexes using system stored procedure
    # limit it to 10, otherwise you run out of horizontal space
    q.execute ('sp_helpindex "%s.%s"' % (table_schema, table_name))
    indexes = q.fetchall ()[:9]

    # pull triggers on this table using system stored procedure
    q.execute ('sp_helptrigger "%s.%s"' % (table_schema, table_name))
    triggers = [i[:5] for i in q.fetchall ()]

    # find tables which this table references
    q.execute ("sp_fkeys @fktable_name='%s', @fktable_owner='%s'" % (table_name, table_schema))
    # Pull out (fk_name, key_seq, pk_name, pktable_name, pk_col_name, fktable_name, fk_col_name, update_action, delete_action)
    #   and sort in that order so that fk_name, key_seq are grouped together in the right order.
    referenced_by_this = [(i[11], i[8], i[12], i[2], i[3], i[6], i[7], i[9], i[10]) for i in q.fetchall ()]
    referenced_by_this.extend (tables_referenced_by_this)
    referenced_by_this.sort ()
  
    # find tables which reference this one
    q.execute ("sp_fkeys @pktable_name='%s', @pktable_owner='%s'" % (table_name, table_schema))
    # Pull out (fk_name, key_seq, pk_name, pktable_name, pk_col_name, fktable_name, fk_col_name, update_action, delete_action)
    #   and sort in that order so that fk_name, key_seq are grouped together in the right order.
    references_this = [(i[11], i[8], i[12], i[2], i[3], i[6], i[7], i[9], i[10]) for i in q.fetchall ()]
    references_this.extend (tables_referencing_this)
    references_this.sort ()
  
  # return the column list, the keys and the indexes for this table
  return (cols, ordered_keys, indexes, triggers, referenced_by_this, references_this)

def column_info (col):
  if col[X_IS_NULLABLE] == "YES":
    notnull_string = ""
  else:
    notnull_string = chr (117) # zapf-style filled diamond

  datatype = col[X_DATA_TYPE]
  if datatype in ("char", "varchar", "text"):
    datatype_string =  "%s (%d)" % (datatype, col[X_CHARACTER_MAXIMUM_LENGTH])
#  elif datatype in ("bit", "int", "smallint", "tinyint"):
#    datatype_string = "%s (%d,%d)" % (datatype, col[X_NUMERIC_PRECISION], col[X_NUMERIC_SCALE])
#  elif datatype in ("decimal", "numeric", "money", "smallmoney", "float", "real"):
#    datatype_string = "%s (%d,%d)" % (datatype, col[X_NUMERIC_PRECISION], col[X_NUMERIC_SCALE])
#  elif datatype in ("datetime", "smalldatetime"):
#    datatype_string = "%s (%d)" % (datatype, col[X_DATETIME_PRECISION])
  else:
    datatype_string = datatype

  return (col[X_COLUMN_NAME], datatype_string.lower (), notnull_string)

def list_table (db, pdf, table_type, table_schema, table_name, description, tables_referenced_by_this, tables_referencing_this, callback):
  import creosote
  if table_schema == 'dbo':
    full_table_name = table_name
  else:
    full_table_name = table_schema + "." + table_name
  status = "Listing %s %s" % (table_type, full_table_name)
  if callback: callback (status)
  
  layout = pdf.layout ()

  if table_type == "view":
    pdf.set_header (("", ">> %s <<" % full_table_name, ""), HexColor ("#003366"))
  else:
    pdf.set_header (("", ">> %s <<" % full_table_name, ""), HexColor ("#990000"))
  pdf.start_page ()
  pdf.set_bookmark (full_table_name)
  pdf.add_index (full_table_name, full_table_name, 0, 0)

  if table_type == "table":
    pdf.use_style ("description")
    pdf.print_text (text=description, wrap=1)

  if table_type == "view":
    name = os.path.join (r"o:\scripts\view_backup", "%s.sql" % table_name)
    if os.path.exists (name):
      pseudo_code = pcode.extract_pcodes_from_sql (open (name).readlines ())
      if pseudo_code:
        for (is_special, section) in pseudo_code:
          list_procedure_section (pdf, section, is_special)
          pdf.tab (dy=pdf.style ().space_after)

  (cols, keys, indexes, triggers, referenced_by_this, references_this) = table_info (db, table_type, table_schema, table_name, tables_referenced_by_this, tables_referencing_this)

  col_indexes = []
  primary_index = None
  for (iname, itypes, icolumns) in indexes:
    if "statistics" not in [itype.strip () for itype in itypes.split (",")]:
      col_indexes.append ([icol.strip () for icol in icolumns.split (',')])
      if col_indexes[-1] == keys:
        primary_index = len (col_indexes) - 1

  pdf.go (x=0)
  pdf.tab (dy=layout.vgutter)
  for col in cols:
    (name, datatype, notnull) = column_info (col)
    pdf.go (x=0)
    pdf.use_style ("not null")
    pdf.textOut (notnull)
    pdf.go (x=0.25 * inch)
    pdf.use_style ("column name")
    pdf.textOut (name)
    pdf.go (x=3 * inch)
    pdf.use_style ("column definition")
    pdf.textOut (datatype)

    # for each index which includes this column, print the
    #  number which represents this column's position in that index.
    for i in range (len (col_indexes)):
      if name in col_indexes[i]:
        # indexes are listed at quarter-inch intervals after the datatype
        pdf.go (x=(4 * inch) + (i * 0.25 * inch))
        pdf.use_style ("index pos")
        # primary key index uses solid numbers; other indexes use hollow numbers
        if i == primary_index:
          pdf.textOut (chr (202 + col_indexes[i].index (name))) # dingbat-style closed number
        else:
          pdf.textOut (chr (192 + col_indexes[i].index (name))) # dingbat-style open number

    pdf.textLine ()

  if triggers:
    pdf.tab (dy=pdf.layout ().vgutter)
    pdf.use_style ("h1")
    pdf.textOut ("Triggers")
    pdf.go (x=3 * inch)
    pdf.textOut ("U")
    pdf.go (x=3.5 * inch)
    pdf.textOut ("D")
    pdf.go (x=4 * inch)
    pdf.textOut ("I")
    for (name, owner, is_update, is_delete, is_insert) in triggers:
      pdf.textLine ()
      pdf.use_style ("column name")
      pdf.textOut (name)
      pdf.use_style ("symbol")
      pdf.go (x=3 * inch)
      if is_update: pdf.textOut (chr (52))
      pdf.go (x=3.5 * inch)
      if is_delete: pdf.textOut (chr (52))
      pdf.go (x=4 * inch)
      if is_insert: pdf.textOut (chr (52))
    pdf.textLine ()

  _first_table = 0
  _pointer = 2.5 * inch
  _second_table = 3 * inch

  if referenced_by_this:
    pdf.tab (dy=pdf.layout ().vgutter)
    pdf.use_style ("h1")
    pdf.textLine ("Tables which %s references" % full_table_name)
    _fkname = None
    for fk in referenced_by_this:
      if fk[0] <> _fkname:
        _fkname = fk[0]
        pdf.use_style ("referential header")
        pdf.go (x=_first_table)
        pdf.textOut ("%s" % (_fkname,))
        pdf.go (x=_second_table)
        pdf.textLine ("%s.%s" % (fk[3], fk[2]))
      pdf.use_style ("referential")
      pdf.go (x=_first_table + pdf.layout ().hgutter)
      pdf.textOut (fk[6])
      pdf.go (x=_pointer)
      pdf.textOut (chr (187))
      pdf.go (x=_second_table + pdf.layout ().hgutter)
      pdf.textOut (fk[4])
      pdf.textLine ()

  if references_this:
    pdf.tab (dy=pdf.layout ().vgutter)
    pdf.use_style ("h1")
    pdf.textLine ("Tables which reference %s" % full_table_name)
    _fkname = None
    for fk in references_this:
      if fk[0] <> _fkname:
        _fkname = fk[0]
        pdf.use_style ("referential header")
        pdf.go (x=_first_table)
        pdf.textOut ("%s" % (fk[2],))
        pdf.go (x=_second_table)
        pdf.textLine ("%s.%s" % (fk[5], _fkname))
      pdf.use_style ("referential")
      pdf.go (x=_first_table + pdf.layout ().hgutter)
      pdf.textOut (fk[4])
      pdf.go (x=_pointer)
      pdf.textOut (chr (171))
      pdf.go (x=_second_table + pdf.layout ().hgutter)
      pdf.textOut (fk[6])
      pdf.textLine ()

##  _n_indexes_listed = 0
##  pdf.tab (dy=layout.vgutter)
##  pdf.use_style ("h1")
##  pdf.textLine ("INDEXES")
##  for (iname, itypes, icolumns) in indexes:
##    if "statistics" not in [i.strip () for i in itypes.split (",")]:
##      _n_indexes_listed += 1
##      pdf.use_style ("h2")
##      pdf.go (x=0)
##      pdf.textLine (iname)
##      pdf.use_style ("description")
##      pdf.textLine (itypes)
##      pdf.use_style ("column name")
##      for i in icolumns.split (","):
##        pdf.tab (dx=0.25 * inch)
##        pdf.textLine (i.strip ())
##      pdf.tab (dy=layout.vgutter)
##
##  if _n_indexes_listed == 0:
##    pdf.use_style ("column name")
##    pdf.tab (dx=0.25 * inch)
##    pdf.textLine ("None")

  pdf.end_page ()

def list_tables (db, pdf, tables, views, filter_text, callback):
  pdf._layout.rmargin = inch  

  o = odbc.DriverConnect (r"Driver={Microsoft Excel Driver (*.xls)};DBQ=o:\tracker\documents\objects.xls;DriverID=790")
  q = o.cursor ()
  q.execute ("SELECT table_name, description FROM [table_descriptions$]")
  table_descriptions = {}
  tables_referenced_by_this = {}
  tables_referencing_this = {}
  for (table_name, description) in q.fetchall ():
    table_descriptions[table_name] = description
  q.execute ("SELECT FKTABLE_NAME, FK_NAME, KEY_SEQ, PK_NAME, PKTABLE_NAME, PKCOLUMN_NAME, FKTABLE_NAME, FKCOLUMN_NAME, NULL, NULL FROM [fkeys$]")
  for referenced_by_this in q.fetchall ():
    if not tables_referenced_by_this.has_key (referenced_by_this[0]):
      tables_referenced_by_this[referenced_by_this[0]] = []
    tables_referenced_by_this[referenced_by_this[0]].append (referenced_by_this[1:])
  q.execute ("SELECT PKTABLE_NAME, FK_NAME, KEY_SEQ, PK_NAME, PKTABLE_NAME, PKCOLUMN_NAME, FKTABLE_NAME, FKCOLUMN_NAME, NULL, NULL FROM [fkeys$]")
  for referencing_this in q.fetchall ():
    if not tables_referencing_this.has_key (referencing_this[0]):
      tables_referencing_this[referencing_this[0]] = []
    tables_referencing_this[referencing_this[0]].append (referencing_this[1:])
  q.close ()
  o.close ()
  
  q = db.cursor ()
  q.execute ("""
    SELECT
      LOWER (t.TABLE_TYPE) AS TABLE_TYPE,
      t.TABLE_SCHEMA,
      t.TABLE_NAME
    FROM
      INFORMATION_SCHEMA.TABLES t
    WHERE
      t.TABLE_SCHEMA <> 'INFORMATION_SCHEMA' AND
      t.TABLE_TYPE IN ('%s', '%s')
    AND
      LOWER (t.TABLE_NAME) NOT LIKE 'z%%' AND
      LOWER (t.TABLE_NAME) NOT LIKE 'tmp%%'
    AND
      LOWER (t.TABLE_NAME) NOT IN ('sysalternates', 'sysconstraints', 'syssegments', 'dtproperties')
    AND
      LOWER (t.TABLE_NAME) LIKE '%s'
    ORDER BY
      t.TABLE_NAME
  """ % (("", "BASE TABLE")[tables], ("", "VIEW")[views], filter_text.lower ())
  )
  for (type, schema, tab) in q.fetchall ():
    if not schema.startswith ("TDI.CO.UK"):
      creosote.spew ("%s.%s" % (schema, tab))
      try:
        list_table (db, pdf, type, schema, tab, table_descriptions[tab], tables_referenced_by_this[tab], tables_referencing_this[tab], callback)
      except KeyError:
        list_table (db, pdf, type, schema, tab, "???", [], [], callback)

  q.close ()


def list_procedure_section (pdf, section, is_special):
  # Use a crude tab mechanism to render the leading spaces in the pseudo-code:
  #  tabs are converted to 2 spaces
  #  each space is converted to a tab setting in the current layout
  #  the remainder of the line is output at that offset from the left margin
  # NB word-wrapping is used with a hanging indent
  if is_special:
    pdf.use_style ("special pseudo-code")
  else:
    pdf.use_style ("pseudo-code")
  for line in section:
    n_spaces = len (line.replace ("\t", "  ")) - len (line.replace ("\t", "  ").lstrip ())
    pdf.go (pdf.layout ().tabs[n_spaces])
    pdf.print_text (line[n_spaces:], wrap=1, hanging_indent=pdf.layout ().tabs[n_spaces + 1])
    pdf.textLine ()
  
def list_procedure (pdf, name, sections):
  pdf.set_header ((name, "", ""), HexColor ("#006633")) # dark green banner
  pdf.start_page ()

  for (is_special, section) in sections:
    list_procedure_section (pdf, section, is_special)
    pdf.tab (dy=pdf.style ().space_after)

  pdf.end_page ()  

def list_procedures (db, pdf, callback):
  import glob, pcode, os.path

  pdf._layout.rmargin = 1.5 * inch  

  SQL_SCRIPT_DIR = r"o:\scripts\sp_backup"
  dirs = (SQL_SCRIPT_DIR, r"o:\scripts\triggers")
  for d in dirs:
    for name in glob.glob ("%s\\*.sql" % d):
      status = "listing %s" % name
      if callback: callback (status)
      pseudo_code = pcode.extract_pcodes_from_sql (open (name).readlines ())
      if pseudo_code:
        list_procedure (pdf, os.path.split (name)[-1], pseudo_code)
    

##  q = db.cursor ()
##  q.execute ("SELECT id, name FROM sysobjects WHERE xtype = 'P' AND name = 'sp_get_totals'")
##  sps = q.fetchall ()
##  q.close ()
##
##  for sp in sps:
##    q.execute ("""
##      SELECT
##        text
##      FROM
##        syscomments com
##      WHERE
##        id = %d
##      AND
##        encrypted = 0
##      ORDER BY
##        colid
##    """ % sp[0])
##    lines = '\n'.join ([i[0] for i in q.fetchall ()]).split ('\n')
      

def main ((nt_server, username, password, database_name), pdf_file=None, procedures=1, tables=1, views=1, filter_text=None, callback=None):
  import time
  ## print "Started at %s" % time.asctime ()

  ## print r"Documenting \\%s\%s" % (nt_server, database_name)
  db = MSSQL.connect (nt_server, "", "", database_name)
  
  layout = layout_definition ()
  (layout.width, layout.height) = A4
  layout.lmargin = inch
  layout.rmargin = inch
  layout.tmargin = 0.75 * inch
  layout.bmargin = 0.75 * inch
  layout.vgutter = inch / 4
  layout.hgutter = inch / 4
  # set 20 tabs at 1/12" intervals, including one at zero
  layout.tabs = [i * (inch / 12) for i in range (20)]

  filename = pdf_file or r"r:\it\doc's\cas\%s.pdf" % database_name
  pdf = pdf_document (filename, layout)

  try:
    pdf.set_footer ((r"Database \\%s\%s" % (nt_server, database_name), "", "Page %p"))
    pdf.add_style ("h1", ("Helvetica-Bold", 13))
    pdf.add_style ("h2", ("Helvetica-Bold", 12))
    pdf.add_style ("table name", ("Helvetica-Bold", 12))
    pdf.add_style ("description", ("Helvetica-Oblique", 11))
    pdf.add_style ("column name", ("Helvetica", 11))
    pdf.add_style ("index pos", ("ZapfDingbats", 11))
    pdf.add_style ("column definition", ("Helvetica-Bold", 11))
    pdf.add_style ("not null", ("ZapfDingbats", 11))
    pdf.add_style ("code", ("Courier", 8))
    pdf.add_style ("pseudo-code", ("Courier", 8, inch / 12))
    pdf.add_style ("special pseudo-code", ("Courier-Bold", 9, inch / 4))
    pdf.add_style ("symbol", ("ZapfDingbats", 11))
    pdf.add_style ("referential", ("Helvetica", 9))
    pdf.add_style ("referential header", ("Helvetica-Bold", 9))

    # Override the default header style of Helvetica-10
    pdf.add_style ("header", ("Helvetica-Bold", 14))

    if procedures:
      list_procedures (db, pdf, callback)
    if tables or views:
      filter_text = filter_text or "%"
      list_tables (db, pdf, tables, views, filter_text, callback)

  finally:
    if callback: callback ("Writing PDF to file...")
    obtain_lock_on_file (filename)
    pdf.close (allow_retries=1)

    db.close ()
    db = None

if __name__ == '__main__':
  from wxPython.wx import *
  import os.path
  import sys

  W = 160
  H = 100
  ICON_FILE = "dbdoc.ico"

  class _file_drop_target (wxFileDropTarget):
    """
    _file_drop_target - local class for handling files dropped
      onto the panel.
    """

    def __init__ (self, pdf_text):
      """
      Parameters:
        pdf_text - text control containing PDF filename
      """
      wxFileDropTarget.__init__ (self)
      self.pdf_text = pdf_text

    def OnDropFiles (self, x, y, filenames):
      """
      More than one file may be dropped. Crudely,
       go through the lot, picking last one of each
       type (if any) to go into the text controls and
       ignore anything else.
      """
      for filename in filenames:
        ext = os.path.splitext (filename)[-1].upper ()
        if ext == '.PDF':
          self.pdf_text.SetValue (filename)
  

  class frame (wxFrame):

    def __init__ (self, parent, id, title):
      """
      This little frame (I avoided using a MiniFrame because I wanted a
       cursor) contains the text controls and buttons to select a database
       and a PDF filename and to document the one into the other
      """
      wxFrame.__init__ (self, parent, id, title, wxPoint (100, 100), wxSize (3 * W, 145), wxCAPTION | wxMINIMIZE_BOX | wxSYSTEM_MENU | wxSIMPLE_BORDER)
      if os.path.isfile (ICON_FILE):
        self.SetIcon (wxIcon (ICON_FILE, wxBITMAP_TYPE_ICO))

      config = wxConfig ("dbdoc")

      self.panel1 = wxPanel (self, -1)

      self.status_text = wxStaticText (self.panel1, -1, "Waiting to start...", wxPoint (5, 5), wxSize (465, 20), wxST_NO_AUTORESIZE)
      self.status_text.SetBackgroundColour (wxNamedColour ("Spring Green"))
      self.status_text.SetForegroundColour (wxNamedColour ("Navy"))
      
      b = wxButton (self.panel1, 30, "Save as", wxPoint (5, 30), wxSize (80, 25))
      b.SetBackgroundColour (wxBLUE)
      b.SetForegroundColour (wxWHITE)
      self.pdf_text = wxTextCtrl (self.panel1, 40, config.Read ("pdf"), wxPoint (90, 30), wxSize (380, 25))

      self.databases = mssql.DATABASES
      wxStaticText (self.panel1, -1, "Database", wxPoint (5, 65), wxSize (80, 25), wxALIGN_RIGHT)
      self.database_choice = wxChoice (self.panel1, 35, wxPoint (90, 60), wxSize (80, 25), self.databases.keys ())
      database = config.Read ("database")
      if database:
        self.database_choice.SetStringSelection (database)
      else:
        self.database_choice.SetSelection (0)

      self.cb_procedures = wxCheckBox (self.panel1, 45, "Procedures ?", wxPoint (190, 60), wxSize (100, 25), wxBORDER)
      self.cb_procedures.SetValue (config.ReadInt ("procedures", 1))
      self.cb_tables = wxCheckBox (self.panel1, 46, "Tables ?", wxPoint (295, 60), wxSize (80, 25), wxBORDER)
      self.cb_tables.SetValue (config.ReadInt ("tables", 0))
      self.cb_views = wxCheckBox (self.panel1, 47, "Views ?", wxPoint (380, 60), wxSize (80, 25), wxBORDER)
      self.cb_views.SetValue (config.ReadInt ("views", 0))

      wxStaticText (self.panel1, -1, "Filter", wxPoint (295, 95), wxSize (35, 25))
      self.filter_text = wxTextCtrl (self.panel1, 49, config.Read ("filter"), wxPoint (325, 90), wxSize (135, 25))

      self.btn_doit = wxButton (self.panel1, 50, "Do it!", wxPoint (5, 90), wxSize (80, 25))
      self.btn_doit.SetBackgroundColour (wxColour (64, 128, 128))
      self.btn_doit.SetForegroundColour (wxWHITE)
      self.enable_doit ()

      b = wxButton (self.panel1, 60, "Cancel", wxPoint (90, 90), wxSize (80, 25))
      b.SetBackgroundColour (wxColour (192, 0, 0))
      b.SetForegroundColour (wxWHITE)

      self.panel1.SetDropTarget (_file_drop_target (self.pdf_text))

      EVT_BUTTON (self, 30, self.OnSaveAs)
      EVT_BUTTON (self, 50, self.OnDoIt)
      EVT_BUTTON (self, 60, self.OnDontDoIt)
      EVT_CLOSE (self, self.OnCloseWindow)
      EVT_TEXT (self, 20, self.EvtText)
      EVT_TEXT (self, 40, self.EvtText)

      #
      # ESC - exit the program
      # RETURN - Hit the Do It! key
      #
      self.SetAcceleratorTable (wxAcceleratorTable ([(wxACCEL_NORMAL, WXK_ESCAPE, 60), (wxACCEL_NORMAL, WXK_RETURN, 50)]))

    def enable_doit (self):
      """
      Only allow the transformation to go ahead if the pdf specified
       is indeed a valid file.
       No check is made as to its contents.
      """
      self.btn_doit.Enable (os.path.isdir (os.path.dirname (self.pdf_text.GetValue ())))
    
    def EvtText (self, event):
      """
      If the filename changes, check that it's still valid
       to go ahead.
      """
      self.enable_doit ()

    def OnCloseWindow (self, event):
      self.Destroy ()

    def OnSaveAs (self, event):
      """
      If the Save As button is pressed, open a standard file
       dialog and put the first result into the text box,
       discarding the others (if any).
      """
      try:
        dlg = wxFileDialog (self.panel1, "Save as", os.path.dirname (self.pdf_text.GetValue ()), "", "*.pdf", wxSAVE | wxOVERWRITE_PROMPT)
        if dlg.ShowModal () == wxID_OK:
          filename = dlg.GetPaths ()[0]
          self.pdf_text.SetValue (filename)
      finally:
        dlg.Destroy()

    def status_callback (self, status_text):
      self.status_text.SetLabel (status_text)
      wxYield ()
      
    def OnDoIt (self, event):
      """
      If all files are specified and the user presses
       the [Do it!] button, save the current settings
       for next time and call db_doc.main with the values 
       specified.
      """
      wxBeginBusyCursor ()
      try:
        try:
          database_choice = self.database_choice.GetStringSelection ()
          config = wxConfig ("dbdoc")
          config.Write ("pdf", self.pdf_text.GetValue ())
          config.WriteInt ("procedures", self.cb_procedures.GetValue ())
          config.WriteInt ("tables", self.cb_tables.GetValue ())
          config.WriteInt ("views", self.cb_views.GetValue ())
          config.Write ("database", database_choice)
          config.Write ("filter", self.filter_text.GetValue ())
          main (
            self.databases[database_choice], 
            self.pdf_text.GetValue (),
            self.cb_procedures.GetValue (),
            self.cb_tables.GetValue (),
            self.cb_views.GetValue (),
            self.filter_text.GetValue (),
            self.status_callback
          )
        except:
          import traceback, sys, time
          (xtype, xvalue) = sys.exc_info ()[:2]
          creosote.spew (time.asctime () + " - " + "Problems!")
          creosote.spew ("\n".join (traceback.format_exception_only (xtype, xvalue)))
          raise
      finally:
        wxEndBusyCursor ()
        self.Close (true)

    def OnDontDoIt (self, event):
      self.Close (true)

  class app (wxApp):

    def OnInit (self):
      f1 = frame (None, -1, "Document a Database")
      f1.Show (true)

      self.SetTopWindow (f1)
      return true

def callback (text):
  print text

def obtain_lock_on_file (filename):
  while 1:
    try:
      win32file.CreateFile (
        filename,
        win32file.GENERIC_WRITE,
        0,
        None,
        win32file.OPEN_ALWAYS,
        0,
        0
      )
    except win32file.error:
      raw_input ("Press enter when the PDF is available...")
    else:
      break

try:

  #
  # If no extra parameters are supplied, run the GUI
  #
  if len (sys.argv) == 1:
    a0 = app (1)
    a0.MainLoop ()

  else:
    DEFAULT_DATABASE = "LIVE"
    DEFAULT_FILENAME = DEFAULT_DATABASE + ".PDF"
    DEFAULT_OBJECTS = "PTV"
    DEFAULT_FILTER = ""

    try: database = sys.argv[1] or DEFAULT_DATABASE
    except: database = DEFAULT_DATABASE

    try: filename = sys.argv[2] or DEFAULT_FILENAME
    except: filename = DEFAULT_FILENAME

    try: objects = sys.argv[3] or DEFAULT_OBJECTS
    except: objects = DEFAULT_OBJECTS
    objects = list (objects.upper ())

    try: filter = sys.argv[4] or DEFAULT_FILTER
    except: filter = DEFAULT_FILTER

    main (
      DATABASES[database],
      filename,
      'P' in objects,
      'T' in objects,
      'V' in objects,
      filter,
      callback
    )

except:
  import traceback, sys, time
  (xtype, xvalue) = sys.exc_info ()[:2]
  print time.asctime () + " - " + "Problems!"
  creosote.spew (time.asctime () + " - " + "Problems!")
  print "\n".join (traceback.format_exception_only (xtype, xvalue))
  creosote.spew ("\n".join (traceback.format_exception_only (xtype, xvalue)))
  raise

