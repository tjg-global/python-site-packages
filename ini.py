from __future__ import generators
from ConfigParser import *
from cStringIO import StringIO

#
# Make parser case-sensitive
#
ConfigParser.optionxform = str

def _set(self, key, value):
    self.__dict__[key] = value

class Section(object):

    def __init__(self, ini, section_name):
        _set(self, "ini", ini)
        _set(self, "section_name", section_name)

    def __getitem__(self, key, none_if_absent=1):
        try:
            return self.ini._get(self.section_name, key)
        except NoOptionError:
            if none_if_absent:
                return None
            else:
                raise NoOptionError

    def __getattr__(self, key):
        return self[key]

    def __setitem__(self, key, value):
        self.ini._set(self.section_name, key, value)

    def __setattr__(self, key, value):
        self[key] = value

    def __iter__(self):
        for option in self.options():
            yield option, self[option]
    items = __iter__

    def __str__(self):
        return "<Section %s>" % self.section_name

    def __repr__(self):
        return self.__str__()

    def __contains__(self, option):
        return self.ini._contains_option_(self.section_name, option)

    def __len__(self):
        return len(self.options())

    def options(self):
        return self.ini.options(self.section_name)

class Ini(object):

    def __init__(self, filenames=None):
        _set(self, "ini_file", ConfigParser())
        self.filenames = filenames or []
        self.reload()

    def reload(self):
        self.ini_file.read(self.filenames)

    def __getattr__(self, key):
        return self[key]

    def __getitem__(self, key):
        if not self.ini_file.has_section(key):
            self.ini_file.add_section(key)
        return Section(self, key)

    def _get(self, *args):
        return self.ini_file.get(*args)

    def _set(self, *args):
        return self.ini_file.set(*args)

    def __str__(self):
        s = StringIO()
        self.ini_file.write(s)
        return s.getvalue()

    def __repr__(self):
        return "<Ini>"

    def __contains__(self, section):
        return self.ini_file.has_section(section)

    def _contains_option_(self, section, option):
        return self.ini_file.has_option(section, option)

    def __len__(self):
        return len(self.sections())

    def __iter__(self):
        for section in self.sections():
            yield section, self[section]

    def sections(self):
        return self.ini_file.sections()

    def options(self, section):
        return self.ini_file.options(section)

    def write(self, filename):
        self.ini_file.write(open(filename, "w"))

