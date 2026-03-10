def tempcopy (input_pattern, mangle_filenames=0):
  """tempcopy - copy a pattern of files to a temporary directory

  input_pattern - some shell pattern of files, eg c:/temp/*.pdf
  mangle_filenames - make temporary versions of files copied
  """
  import glob
  import os, os.path
  import shutil
  import tempfile

  #
  # Create a temporary directory and ensure that
  #  it ends with the right delimeter.
  #
  tempdir = os.path.normpath (os.path.join (tempfile.mktemp (), ""))
  os.mkdir (tempdir)

  #
  # Copy each of the input files to the temporary directory.
  # If name mangling was specified, generate an arbitrary name
  #  for each file, using the original extension.
  #
  i = 0
  for f in glob.glob (input_pattern):
    if mangle_filenames:
      shutil.copy (f, os.path.join (tempdir, "%05d" % i) + os.path.splitext (f)[1])
      i += 1
    else:
      shutil.copy (f, tempdir)

  return tempdir

