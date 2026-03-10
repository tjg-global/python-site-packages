import os, sys
import zipfile
from glob import glob
from fnmatch import fnmatch

COMPRESSIONS = (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)

def zip (filename, path=".", extensions="", compression=1, move=0):
  """zip - create a zipfile from named extensions in a path

  filename is the name of the zip file to be created.
  path is a valid path containing the files to be archived. The default
   is the current directory.
  extensions is either a string or a tuple of strings containing
   patterns of file names. The default is all files.
  compression is 1 (the default) for compression, 0 for no compression
  move is 1 if the files are to be deleted after zipping.

  eg
    zipup (filename="logs.zip", path="c:/temp", extensions="*.log", move=1)
    zipup ("archives", "c:/arc", ("*.zip", "*.arc"))
  """
  (base, ext) = os.path.splitext (filename)
  filename = "%s.zip" % base

  if type (extensions) == type (""):
    extensions = (extensions,)

  z = zipfile.ZipFile (filename, "w", COMPRESSIONS[compression])
  try:
    for ext in extensions:
      print (ext).upper ()
      for f in glob (os.path.join (path, ext)):
        #
        # Don't attempt to zip the zipfile you're creating!
        #
        if not fnmatch (os.path.basename (f), filename):
          print f
          z.write (f)

  finally:
    z.close ()

  #
  # If the files have successfully been stored, remove
  #  them if a move was requested.
  #
  if move:
    for f in glob (os.path.join (path, ext)):
      os.remove (f)

def visit (z, dir, names):
  for name in names:
    filename = os.path.join (dir, name)
    if os.path.isfile (filename) and os.path.abspath (filename) <> os.path.abspath (z.filename):
      print filename
      z.write (filename)

def zipdir (filename, path=".", compression=1):
  z = zipfile.ZipFile (filename, "w", COMPRESSIONS[compression])
  try:
    os.path.walk (path, visit, z)
  finally:
    z.close ()

