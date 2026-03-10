#
# DATE MATCHER re.match ("(\d{1,2}[ /\-.](?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[ /\-.](?:\d\d)?\d\d)"
#
from __future__ import with_statement
import error_handler
import os, sys
import datetime
import socket
import tempfile
import time

import win32api
import win32ui

import active_directory
import ini
import sql
import sql2xllib
import smtpmail
from winsys import dialogs

DATE_FORMAT = "%Y%m%d"

with open (r"\\vogbs001x\magic\cas\reports\usage.log", "a") as f:
  f.write (
    "%s\t%-10s\t%s\n" % (
      time.asctime (),
      win32api.GetUserName (),
      os.path.basename (os.path.dirname (os.path.abspath (sys.argv[0])))
    )
  )

INI_FILENAME = "settings.%s.ini" % win32api.GetUserName ()

def xl_running_object_exists(xl_filename):
  """ Iterate through the Running Object table to see if the output file is
  already open."""

  import pythoncom
  import win32com.client
  filename = os.path.split(xl_filename)[1]
  for monikers in pythoncom.GetRunningObjectTable ():
    context = pythoncom.CreateBindCtx (0)
    name = monikers.GetDisplayName (context, None)
    if name.endswith (filename):
      return True
  else:
    return False

def as_code (text):
  return "_".join (text.lower ().split ())

def sql2xl (
  title,
  params=[],
  save_params=True,
  sql_filename=None,
  xls_filename=None,
  database=None,
  email=True,
  open_afterwards=True,
  description=""
):

  converters = {
    datetime.date : lambda d : d.strftime (DATE_FORMAT)
  }

  def sql2xllib_progress (*args):
    options = dict (
      (as_code (param), converters.get (type (args[i]), lambda x : x) (args[i]))
        for (i, (param, default)) in enumerate (params)
    )
    if save_params:
      for option, value in options.items ():
        settings[option] = value or ""
      settings_ini.write (INI_FILENAME)

    #
    # Account for embedded single-quotes inside strings
    #
    options = dict ((k, v.replace ("'", "''") if isinstance (v, basestring) else v) for (k, v) in options.items ())
    parameters = dict ((" ".join (i.title () for i in k.split ("_")), v) for (k, v) in sorted (options.items ()))
    full_title = " ".join (i.title () for i in title.split ("_"))
    full_description = "%s\n\n%s\n\nParameters:\n%s\n\n" % (full_title, description, "\n".join ("  %s => %s" % (k, v) for (k, v) in parameters.items ()))
    sql_text = open(sql_filename).read().decode("cp1252")
    query = sql_text % options
    for info in sql2xllib.query2xl (
      db=sql.database (options.get ('database', database)),
      query=query.encode("cp1252"),
      spreadsheet=xls_filename,
      sheet_names=1, landscape=1, one_page_wide=1,
      description=full_description
    ):
      yield info

    #
    # Only offer the choice to email if it is possible.
    #
    if can_email and options['email']:
      smtpmail.send (
        recipients=None,
        subject=title,
        message_text=full_description,
        attachments= [xls_filename]
      )
    else:
      if open_afterwards:
        if can_write_xl_file:
          os.startfile (xls_filename)
        else:
          raise RuntimeError ("Shouldn't have got here without being able to write")

  basename = as_code (title)
  if sql_filename is None:
    sql_filename = "%s.sql" % basename
  if xls_filename is None:
    xls_filename = os.path.join (tempfile.gettempdir (), "%s.%s.xlsx" % (basename, time.strftime ("%Y%m%d")))
  if database is None:
    database = "LIVE"

  #
  # Check that port 25 can be opened (for SMTP to email out the results) and
  # default the email parameter accordingly. Also check that a file of the same
  # name is not already open in Excel. Present appropriate messages to the user.
  #
  try:
    socket.setdefaulttimeout(5)
    socket.socket().connect((smtpmail.SMTP_SERVER, 25))
    can_email = True
  except socket.error:
    can_email = False

  can_write_xl_file = not  xl_running_object_exists(xls_filename)

  if (not can_email) and (not can_write_xl_file):
    win32ui.MessageBox ("\nCan neither email or open named excel file.")
    sys.exit()
  if not can_write_xl_file:
    if win32ui.MessageBox ("\nFile already open in Excel - Close it and press OK to continue or press Cancel to exit.", "Python Reports", 1 ) == 2:
      sys.exit()

  if (not can_email) and can_write_xl_file:
    win32ui.MessageBox ("\nCannot email report - Call IT Helpdesk. Opening spreadsheet in Excel.")

  params.append (("Email", can_email and email))

  fields = dict ((as_code (param), default) for (param, default) in params)
  settings_ini = ini.Ini (INI_FILENAME)
  settings = settings_ini.settings

  for k, v in dict (list (settings)).items ():
    if k in fields:
      default = fields[k]
      if isinstance(default, bool):
        fields[k] = True if v == "True" else False
      elif isinstance(default, list):
        fields[k] = [v] + [i for i in default if i != v]
      elif isinstance(default, tuple):
        fields[k] = tuple([v] + [i for i in default if i != v])
      elif isinstance(default, datetime.date):
        if v.strip():
          fields[k] = datetime.datetime.strptime(v, DATE_FORMAT).date()
        else:
          fields[k] = ""
      else:
        fields[k] = v
    else:
      fields[k] = v

  dialogs.progress_dialog (
    title,
    sql2xllib_progress,
    *[(param, fields[as_code (param)]) for param, default in params]
  )
