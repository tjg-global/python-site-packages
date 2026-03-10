from __future__ import with_statement
import pyodbc

OBJECT_TYPES = {
  "CHECK_CONSTRAINT" : "C",
  "DEFAULT_CONSTRAINT" : "D",
  "FOREIGN_KEY" : "F",
  "FUNCTION" : "FN",
  "STORED_PROCEDURE" : "P",
  "PRIMARY_KEY" : "PK",
  "SYSTEM_TABLE" : "S",
  "TRIGGER" : "TR",
  "TABLE" : "U",
  "UNIQUE_CONSTRAINT" : "UQ",
  "VIEW" : "V"
}
TYPE_OBJECTS = dict ((v, k) for (k, v) in OBJECT_TYPES.items ())
OBJECTS_SQL = """
  SELECT
    obj.id,
    xtype = RTRIM (obj.xtype),
    obj.name
  FROM
    sysobjects AS obj
  ORDER BY
    obj.name
"""

class Cursor (object):
  
  def __init__ (self, connection):
    self._connection = connection
    
  def __enter__ (self):
    self._cursor = self._connection.cursor ()
    return self._cursor
  
  def __exit__ (self, *args):
    self._cursor.close ()

class DB (object):
  
  def __init__ (self, connection):
    self._connection = connection
    
  def fetch (self, sql, params=None):
    with Cursor (self._connection) as q:
      q.execute (sql, params or [])
      for row in q.fetchall ():
        yield row

  def fetchone (self, sql, params=None):
    for row in self.fetch (sql, params):
      return row
      
  def execute (self, sql, params=None):
    for fragment in sql.split ("GO"):
      with Cursor (self._connection) as q:
        q.execute (fragment, params or [])

  def objects (self):
    for obj in self.fetch (OBJECTS_SQL):
      object_type = TYPE_OBJECTS.get (obj.xtype)
      if object_type:
        yield obj.id, object_type, obj.name

def connect (server, database, username="", password="", **kwargs):
  connectors = ["Driver={SQL Server}"]
  connectors.append ("Server=%s" % server)
  connectors.append ("Database=%s" % database)
  if username:
      connectors.append ("UID=%s" % username)
      connectors.append ("PWD=%s" % password)
  else:
      connectors.append ("TrustedConnection=Yes")
  return DB (pyodbc.connect (";".join (connectors), **kwargs))
