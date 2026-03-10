def extract_pcodes (lines, starter="--+", stopper="---", prefix="--", special="*"):
  """extract_pcodes - pull out all lines in a list of strings which constitute pseudo-code

  Pseudo-code may be embedded in a source file, typically in a comment block. A
   pre-determined start and stop line delimit the block. The starter and stopper
   text must be at the start of a line (saving whitespace); starter and stopper lines
   may have other text on them, but the text will be lost as the start and stopper
   lines themselves are not stored.

  A prefix can be identified which will be stripped from the lines; this is typically
   the in-line comment code for the language.

  A special character tagged on the end of a starter tag indicates that the pseudo code
   is to be treated differently later. This will typically be a Procedure header etc., and
   could be rendered in bold.

  eg, calling extract_pcodes against this script with starter="#+", stopper="#-", prefix="#, special=*"
   will return a list of the following tuples:

  (1, ["extract_pcodes", "", "PARAMETERS:", ...])  
  (0, ["FOR each line in the file LOOP", "  Get rid of ...", "  If it's a starter...", ...])
  (0, ["If we've come out of the block in a pcode, add it to the end of the list"])
  """
  #+*
  # extract_pcodes
  #
  # PARAMETERS:
  #   lines - sequence containing lines of text
  #   starter - prefix for line at start of pseudo-code
  #   stopper - prefix for line at end of pseudo-code
  #   prefix - prefix to be removed from the start of all lines of pseudo-code
  #   special - additional string after starter indicating special treatment
  # RETURNS:
  #   list of tuples, each one containing a special flag and a sequence of text lines with no trailing '\n'
  #-

  # <lines> must be a sequence, not a string or a file &c.
  if type (lines) not in (type (()), type ([])):
    raise Exception ("lines parameter must be a sequence")

  #+
  # FOR each line in the file LOOP
  #   Get rid of trailing whitespace
  #   If it's a special starter then start a new pcode section if necessary
  #    and flag it as special.
  #   If it's a normal starter line then start a new pcode section if necessary
  #    and flag it as normal.
  #   If it's a stopper line then close any existing pcode section and add
  #    it to the list.
  #   If we're in a pcode section (ie between starter and stopper), add the
  #    line to the current section, stripping off any prefix and any line-ending
  # END LOOP
  #-
  pcodes = []
  in_pcode = 0
  is_special = 0
  for line in [l.rstrip ().replace ("\t", "  ") for l in lines]:
    if line.lstrip ().startswith (starter + special):
      if not in_pcode:
        pcode = []
        in_pcode = 1
        is_special = 1
    elif line.lstrip ().startswith (starter):
      if not in_pcode:
        pcode = []
        in_pcode = 1
        is_special = 0
    elif line.lstrip ().startswith (stopper):
      if in_pcode:
        pcodes.append ((is_special, pcode))
      in_pcode = 0
      is_special = 0
    else:
      if in_pcode:
        # most comments start with the prefix followed by a space which merely separates
        #  the prefix from the following text; standalone prefix lines however have
        #  no trailing space. So, first convert "<prefix> " strings to be plain "<prefix>"
        #  and then remove all "<prefix>". Finally strip linefeeds.
        # Meanwhile, if this line is a continuation of the line above (denoted by the
        #  fact that its indent is only one space greater) then collapse its leading
        #  space to one space and add it to the previous line as one string.
        l = line.replace (prefix + " ", prefix).replace (prefix, "").replace ("\n", "")
        if pcode and _left_indent (l) - _left_indent (pcode[-1]) == 1:
          pcode[-1] += " " + l.lstrip ()
        else:
          pcode.append (l)

  #+
  # If we've come out of the block in a pcode, add it to the end of the list
  #-
  if in_pcode:
    pcodes.append ((is_special, pcode))

  return pcodes

def extract_pcodes_from_sql (lines):
  """extract_pcodes_from_sql - convenience wrapper around extract_pcodes

  extract_pcodes with a starter of "--+", a stopper of "---" and a prefix = "--"
  """
  return extract_pcodes (lines, starter='--+', stopper='---', prefix = '--')

def extract_pcodes_from_python (lines):
  """extract_pcodes_from_python - convenience wrapper around extract_pcodes

  extract_pcodes with a starter of "#+", a stopper of "#-" and a prefix = "#"
  """
  return extract_pcodes (lines, starter='#+', stopper='#-', prefix = '#')

#
# Helper functions
#
def _left_indent (line):
  "_left_indent - return the number of spaces at the left of a line"
  return len (line) - len (line.lstrip ())

if __name__ == "__main__":
  #
  # If we're running this as a main module, for testing, attempt to process this file
  #   and print the results.
  #
  import inspect
  import pcode

  print
  for (s, p) in pcode.extract_pcodes (open (inspect.getfile (pcode)).readlines (), starter="#+", stopper="#-", prefix="#", special="*"):
    if s: print "SPECIAL!"
    print '\n'.join (p)
    print
