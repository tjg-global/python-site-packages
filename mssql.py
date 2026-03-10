try:
  import pymssql
except ImportError:
  pass
try:
  import adodbapi
except ImportError:
  pass
try:
  import pyodbc
except ImportError:
  pass

DATABASES = {
  "DEV" : ("odbc", "VODEV1.gb.vo.local", "", "", "DEV"),
  "TIM" : ("odbc", "VODEV1.gb.vo.local", "", "", "TimHolding"),
  "PIERS" : ("odbc", "VODEV1.gb.vo.local", "", "", "PiersHolding"),
  "TEST" : ("odbc", "VODEV1.gb.vo.local", "evologinwrt", "12345write", "TEST"),
  "TDI" : ("odbc", "VOLIVE", "", "", "TDI"),
  "LIVE" : ("odbc", "VOLIVE", "", "", "TDI"),
  "RPT" : ("odbc", "VOREPORTS", "", "", "RPT"),
  "HEAT" : ("odbc", "SRVDBHEAT", "heat", "heat", "HEAT"),
  "PLAT" : ("odbc", "VOPLAT", "", "", "TDILive"),
  "EPICOR" : ("odbc", "VOFIN", "", "", "TDI73Live"),
  "DEVTEMP" : ("odbc", "VODEV1.gb.vo.local", "", "", "tempdb"),
  "DEVMASTER" : ("odbc", "VODEV1.gb.vo.local", "", "", "master"),
  "OLAPSTAGING" : ("odbc", "VODEV1.gb.vo.local", "", "", "OLAPStaging"),
  "EOD" : ("odbc", "VOLIVE", "eoduser", "eodprs", "TDI")
}

def odbc_connection (server, database, username="", password="", **kwargs):
  connectors = ["Driver={SQL Server}"]
  connectors.append ("Server=%s" % server)
  connectors.append ("Database=%s" % database)
  if username:
      connectors.append ("UID=%s" % username)
      connectors.append ("PWD=%s" % password)
  else:
      connectors.append ("TrustedConnection=Yes")
  return pyodbc.connect (";".join (connectors), **kwargs)

def mssql_connection (server, database, username, password):
  return pymssql.connect (host=server, user=username, password=password, database=database)
  
def ado_connection (server, database, username="", password=""):
  if username or password:
    return adodbapi.connect ("Provider=SQLOLEDB;Data Source=%s;Initial Catalog=%s;User Id=%s;Password=%s;" % (server, database, username, password))
  else:
    return adodbapi.connect ("Provider=SQLOLEDB;Data Source=%s;Initial Catalog=%s;Integrated Security=SSPI;" % (server, database))

def database (name):
  """Establish a connection to a database.
  name is either the name of one of the
  predefined databases in the DATABASES lookup,
  or is a connection tuple which can be passed
  to the MSSQL connect function
  """
  #
  # Attempt to uppercase the connection
  #  name, in case it is a string and needs
  #  to match a DATABASES key.
  #
  try:
    name = name.upper ()
  except AttributeError:
    pass

  try:
    module_name, server, username, password, database = DATABASES[name]
  except KeyError:
    module_name, server, username, password, database = name

  fn = globals ()["%s_connection" % module_name]
  return fn (server, database, username, password)
