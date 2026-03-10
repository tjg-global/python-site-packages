import threading
import time

import Pyro.core

import sql

def date_from (yyyymmdd):
  """Convert a CAS-style date to a Python 9-tuple"""
  return tuple ([int (yyyymmdd[:4]), int (yyyymmdd[4:6]), int (yyyymmdd[6:8])] + (6 * [0]))

def wrapped (text, wrap_at=40):
  """wrapped -> linefeed-separated version of
   [text] wrapped at [wrap_at]. Embedded linefeeds
   are honoured
  """
  lines = []
  for textline in text.splitlines ():
    line = []
    for word in textline.split ():
      if len (word) + len (" ".join (line)) > wrap_at:
        lines.append (line)
        line = [word]
      else:
        line.append (word)

    if line:
      lines.append (line)

  return "\n".join ([" ".join (line) for line in lines])

def roundby (x, r):
  return r * ((x + (r / 2)) / r)
  
def intround (x):
  return int (x + 0.5)

def formatted_date (yyyymmdd, format="%d %b %Y"):
  """Format date as 1 Jan 2003"""
  return time.strftime (format, date_from (yyyymmdd))

def database_connection (database_name):
  try:
    Pyro.core.initClient ()
    db = Pyro.core.getProxyForURI ("PYRONAME://intranet/db_connector")
    db.connect (database_name)
  except:
    db = sql.sql_database (sql.database (database_name))
  return db

class ReadWriteLock:

  def __init__ (self):
    self._read_ready = threading.Condition (threading.Lock ())
    self._readers = 0

  def acquire_read (self):
    self._read_ready.acquire ()
    try:
      self._readers += 1
    finally:
      self._read_ready.release ()

  def release_read (self):
    self._read_ready.acquire ()
    try:
      self._readers = -1
      if not self._readers:
        self._read_ready.notifyAll ()
    finally:
      self._read_ready.release ()

  def acquire_write (self):
    self._read_ready.acquire ()
    while self._readers > 0:
      self._read_ready.wait ()

  def release_write (self):
    self._read_ready.release ()


