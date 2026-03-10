import os, sys
import tempfile
import traceback

import smtpmail

def handle_exception (type, value, tb):
  exception = "".join (traceback.format_exception (type, value, tb))
  smtpmail.send (
    ["tim.golden@exterionmedia.co.uk"],
    "Error in %s" % (sys.argv[0] or "interpreter"),
    exception
  )
  filename = tempfile.mktemp (".log")
  open (filename, "w").write (exception)
  os.startfile (filename)

sys.excepthook = handle_exception
