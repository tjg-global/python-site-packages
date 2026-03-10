"""Quick-and-dirty logging using the Python logging module
The Python logging module (http://www.red-dove.com/python_logging.html)
 is a richly featured mechanism for generating logging info from Python
 apps, based on log4j and PEP 282.
Most of my requirements for it are simple:
1) Log all messages to stderr
2) Log all non-debug messages to file which is restarted with the app
3) Log important (>= warning) messages to my mailbox

Typical usage of this module will be:

import loggingx

log = loggingx.simple_logger ("sql2xl")
log.info (....)
...
try:
  ...
except:
  log.exception ("Problem...")
"""
import os
import sys
import socket
import time

import logging
import logging.handlers
from logging import DEBUG, INFO, WARN, ERROR, CRITICAL

#
# If possible, try to get the user's full name
#  by querying the NT domain database directly; if
#  this doesn't work (probably because you're on a
#  Win9x machine) try getting via XML-RPC. The RPC
#  is relatively slow, so only use it if you have to.
#
DEFAULT_FULL_NAME = "<Unknown>"
try:
  import nt_domain
  full_name = nt_domain.me.full_name () or DEFAULT_FULL_NAME
except:
  try:
    import win32api
    import xmlrpclib
    username = win32api.GetUserName ()
    full_name = xmlrpclib.Server ("http://intranet:8002").full_name (username) or DEFAULT_FULL_NAME
  except:
    full_name = DEFAULT_FULL_NAME

here = socket.gethostname ()

MAIL_SERVER = "smtp"
MAIL_TO = "tim.golden@cbsoutdoor.co.uk"
MAIL_SUBJECT = "Notification from %s running on " + here + " as " + full_name
LOGGING_DIRECTORY = "."

#
# Index of preset noise levels in order (mail, file, stderr)
# A level of None means no logging on this channel
# 0 is quietest, 9 is loudest
# You'd typically be calling with 5, so that
#  errors and greater get mailed, info and greater
#  go to file and warnings and greater go to stderr
#
VERBOSITIES = {
  0 : (logging.CRITICAL, None, None),
  1 : (logging.CRITICAL, logging.CRITICAL, None,),
  2 : (logging.CRITICAL, logging.CRITICAL, logging.CRITICAL),
  3 : (logging.ERROR, logging.ERROR, logging.ERROR),
  4 : (logging.ERROR, logging.WARN, logging.WARN),
  5 : (logging.ERROR, logging.INFO, logging.WARN),
  6 : (logging.WARN, logging.INFO, logging.WARN),
  7 : (logging.WARN, logging.DEBUG, logging.INFO),
  8 : (logging.INFO, logging.DEBUG, logging.DEBUG),
  9 : (logging.DEBUG, logging.DEBUG, logging.DEBUG)
}

def simple_logger (
  name,
  verbosity=(ERROR, None, WARN),
  mail_server=MAIL_SERVER,
  mail_to=MAIL_TO,
  mail_subject=MAIL_SUBJECT,
  logging_directory=LOGGING_DIRECTORY,
  quiet=0
):
  """Create and return a default logger with the name specified; the
   verbosity refers to mail, file, stderr in that order. Specifying
   one of the standard error levels means that only messages of or
   above that level will be written to that output channel. Specifying
   None means that no output will go to that channel.
  """

  log = logging.getLogger ()
  log.setLevel (logging.DEBUG)

  formatter = logging.Formatter ("%(asctime)s %(module)s %(levelname)-5s %(message)s")

  #
  # Verbosity can be either an index into the VERBOSITIES table or
  #  a specific triplet of logging levels.
  #
  # Treat verbosity as a triplet first; if that fails, treat it as an index
  # If you can't get anything, turn logging off
  #
  try:
    (mail_logging_level, file_logging_level, stderr_logging_level) = verbosity
  except TypeError:
    (mail_logging_level, file_logging_level, stderr_logging_level) = VERBOSITIES.get (verbosity, (None, None, None))

  if mail_logging_level is not None:
    mail_handler = logging.handlers.SMTPHandler (mail_server, full_name, [mail_to], mail_subject % name)
    mail_handler.setLevel (mail_logging_level)
    mail_handler.setFormatter (formatter)
    log.addHandler (mail_handler)

  if file_logging_level is not None:
    today = time.strftime ("%Y%m%d", time.localtime ())
    file_handler = logging.FileHandler (os.path.join (logging_directory, "%s_%s.log" % (name, today)))
    file_handler.setLevel (file_logging_level)
    file_handler.setFormatter (formatter)
    log.addHandler (file_handler)

  if stderr_logging_level is not None:
    stderr_handler = logging.StreamHandler (sys.stderr)
    stderr_handler.setLevel (stderr_logging_level)
    stderr_handler.setFormatter (formatter)
    log.addHandler (stderr_handler)

  if not quiet:
    log.info ("*** Logging at %s ***" % time.asctime ())

  return log

