"""straihghtforward Windows Registry access

<WARNING>
    Since this software modifies registry settings it's imperative
    that you back up both your registry, and your data prior to using
    this software, since even technically correct use can damage your
    system. You are responsible for understanding and desiring the full
    effects and implications of any changes you make to the registry
    using this product."
</WARNING>

This module implements functions to access and manipulate the Windows
Registry. The main goal is to simplify both the substring notation for
registry keys an the access to registry data.

For example, to list the nameservers on a WindowsXP machine, the following
code snippet can be used:

def NameServers():
    from reg import Keys, Value, HKLM
    Services = ["SYSTEM", "CurrentControlSet", "Services"]
    Interfaces = [Services, "Tcpip", "Parameters", "Interfaces"]
    return [Value(HKLM, [Interfaces, interface], "NameServer")
                for interface in Keys(HKLM, Interfaces)
           ]

As you can see, you don't need to open a number of keys, this is done
in the module for you so 'one-shot' access to a part of the registry
is simple.

Another example: find the proxyserver in the registry (from urllib.py)

    Settings = Key(HKCU, ["Software", "Microsoft", "Windows",
                           "CurrentVersion", "Internet Settings"])
    if Value(Settings, name = "ProxyEnable"):
        proxyServer = str(Value(Settings, name = "ProxyServer"))

Here it is more efficient to pre-open a key since more than one value
in the key is referenced.
"""

__license__ = """
    Copyright (C) 2003  Fred Gansevles

    I PROVIDE THE SOFTWARE AND SUPPORT SERVICES (IF ANY) AS IS AND
    WITH ALL FAULTS, AND HEREBY DISCLAIM ALL OTHER WARRANTIES AND
    CONDITIONS, EITHER EXPRESS, IMPLIED OR STATUTORY, INCLUDING, BUT NOT
    LIMITED TO, ANY (IF ANY) IMPLIED WARRANTIES, DUTIES OR CONDITIONS OF
    MERCHANTABILITY, OF FITNESS FOR A PARTICULAR PURPOSE, OF ACCURACY OR
    COMPLETENESS OR RESPONSES, OF RESULTS, OF WORKMANLIKE EFFORT, OF LACK
    OF VIRUSES AND OF LACK OF NEGLIGENCE, ALL WITH REGARD TO THE SOFTWARE,
    AND THE PROVISION OF OR FAILURE TO PROVIDE SUPPORT SERVICES. ALSO,
    THERE IS NO WARRANTY OR CONDITION OF QUIET ENJOYMENT, CORRESPONDENCE
    TO DESCRIPTION OR NON-INFRINGEMENT WITH REGARD TO THE SOFTWARE.

    This package is licensed under the Python 2.2 Open Source License
    (see http://www.python.org/2.2/license)
"""

__author__ = "F. Gansevles <gansevle@ewi.utwente.nl>"
__date__ = "April 7, 2003"
__version__	= "0.1.1"

from _winreg import CloseKey, CreateKey, DeleteKey, DeleteValue,\
                    EnumKey, EnumValue, OpenKey, QueryInfoKey,\
                    QueryValueEx, SetValueEx, error, \
                    HKEY_CLASSES_ROOT, HKEY_CURRENT_CONFIG, HKEY_CURRENT_USER,\
                    HKEY_LOCAL_MACHINE, HKEY_USERS, KEY_READ, KEY_WRITE,\
                    KEY_CREATE_SUB_KEY, REG_BINARY, REG_DWORD, REG_EXPAND_SZ,\
                    REG_MULTI_SZ, REG_NONE, REG_SZ

HKCC            = HKEY_CURRENT_CONFIG
HKCR            = HKEY_CLASSES_ROOT
HKCU            = HKEY_CURRENT_USER
HKLM            = HKEY_LOCAL_MACHINE
HKU             = HKEY_USERS

from types import StringType, UnicodeType, IntType,\
                      LongType, ListType, TupleType, NoneType

StringTypes     = (StringType, UnicodeType)
IntTypes        = (IntType, LongType)
import array


# --- for internal use only ---
__verbose__     = 0

class _action:
    "Baseclass for Key() and Value() actions"
    def __init__(self, name):
        self.__name = name
    def __repr__(self):
        return '.'.join((self.__module__, self.__name))
    __str__ = __repr__

def _reg2py((value, kind)):
    "(internal) convert the registry-value representation to a python-value"
    # only BINARY needs to be converted to a tuple, the other types are
    # already 'correct'
    if kind == REG_BINARY:
        if value:
            a = array.array('B')
            a.fromstring(value)
            value = tuple(a.tolist())
        else:
            value = ()
    return value

def _py2reg(value):
    "(internal) convert the python-value representation to a registry-value"
    ValueType = type(value)
    if ValueType in StringTypes:
        # this is very subtle
        if '%' in value and value.count('%') % 2 == 0:
            kind = REG_EXPAND_SZ
        else:
            kind = REG_SZ
    elif ValueType in IntTypes:
        kind = REG_DWORD
    elif ValueType == ListType:
        kind = REG_MULTI_SZ
    elif ValueType == TupleType:
        # only tuples need to be converted to BINARY, the other types are
        # already 'correct'
        a = array.array('B')
        try:
            a.fromlist(list(value))
        except (TypeError, OverflowError), why:
            raise TypeError, why
        value = a.tostring()
        kind = REG_BINARY
    elif ValueType == NoneType:
        kind = REG_NONE
    else:
        raise TypeError, value
    return value, kind

# for 'pretty-printing' HKEY-s
_str            = {}
_str[HKCC]      = 'HKEY_CURRENT_CONFIG'
_str[HKCR]      = 'HKEY_CLASSES_ROOT'
_str[HKCU]      = 'HKEY_CURRENT_USER'
_str[HKLM]      = 'HKEY_LOCAL_MACHINE'
_str[HKU]       = 'HKEY_USERS'

class HKEY:
    "HKEY - a hive key class"
    def __init__(self, hkey, subkey, mode = KEY_READ):
        if _str.has_key(hkey):
            skey = _str[hkey]
        else:
            skey = str(hkey)
        self.__str = str((skey, subkey))
        self.__key = None
        if mode == KEY_CREATE_SUB_KEY:
            self.__key = CreateKey(int(hkey), join(subkey))
        else:
            self.__key = OpenKey(int(hkey), join(subkey), 0, mode)

    def __int__(self):
        return self.__key

    def __repr__(self):
        return self.__str
    __str__ = __repr__

    def __del__(self):
        if self.__key:
            CloseKey(self.__key)

# --- end of internal use ---

# action parameters for Key() and Value()
DELETE = _action("DELETE")
EXISTS = _action("EXISTS")
CREATE = _action("CREATE")
OPENRW = _action("OPENRW")
OPEN   = _action("OPEN")

# exported data
__all__ = ['CREATE', 'DELETE', 'EXISTS', 'OPEN', 'OPENRW',
           'join', 'Key', 'Keys', 'Value', 'Values',
           'HKCC', 'HKCR', 'HKCU', 'HKLM', 'HKU']

def join(l, sep='\\'):
    """join(list [,sep]) -> string

        Return a string composed of the keys in list, with intervening
        occurrences of sep.  The default separator is a backslash.
        All embedded lists are flattend so that ['a', ['b, 'c'], 'd']
        expands to "a\\b\\c\\d"

    """
    return type(l) in StringTypes and l or sep.join([join(k, sep) for k in l])

def Key(hkey, subkey = '', action = OPEN):
    """Key(HKEY, subkey [,action]) --> action

        If action is OPEN (default), return an opened (readonly) key
        suitable as parameter for Key, Keys, Value and Values.
        If action is OPENRW, return an opened (writable) key suitable as
        parameter for Key, Keys, Value and Values.
        If action is one of EXISTS, CREATE or DELETE then perform the given
        action and return either the action (signals success) or None
        (signals failure)
    """
    try:
        # the actions DeleteKey, OpenKey and CreateKey raise
        # the 'error' exception if they fail
        if action is OPEN:
            # open the key readonly
            return HKEY(hkey, subkey, KEY_READ)
        elif action is OPENRW:
            # open the key writable
            return HKEY(hkey, subkey, KEY_READ|KEY_WRITE)
        elif action is EXISTS:
            HKEY(hkey, subkey, KEY_READ)
        elif action is CREATE:
            HKEY(hkey, subkey, KEY_CREATE_SUB_KEY)
        elif action is DELETE:
            DeleteKey(int(hkey), join(subkey))
        else:
            raise error, "Illegal argument: %s" % `action`
    except (error, TypeError), why:
        if __verbose__:
            print "Key(", `hkey`, `subkey`, `action`, "):", str(why)
        action = None
    return action

def Keys(hkey, subkey = '', action = None):
    """Keys(HKEY, subkey) --> list

        Return a list of the keys in the given (HKEY, subkey)
        If action is DELETE then this key and all it's sub-keys will
        be deleted.
    """
    if action is DELETE:
        for key in Keys(hkey, subkey):
            Keys(hkey, not subkey and key or [subkey, key], DELETE)
        return Key(hkey, subkey, DELETE) # DELETE for success, None for failure
    try:
        key = not subkey and hkey or Key(hkey, subkey)
        ikey = int(key)
        return [EnumKey(ikey, index)
                    for index in range(QueryInfoKey(ikey)[0])
               ]
    except (error, TypeError), why:
        if __verbose__:
            print "Keys(", `hkey`, `subkey`, `action`, "):", str(why)
        return []

def Value(hkey, subkey = '', name = '', value = None):
    """Value(HKEY, subkey, name [,value]) --> value

        If value is given a 'normal' value, set the named value in the
        given (HKEY, subkey). If value is None (or not given) return the
        named value in the key or None if the named value does not exist
        (equivalent with the EXISTS action).
        If value is one of DELETE, EXISTS or CREATE then perform the given
        action and return either the action (signals success) or None
        (signals failure)
        NOTE: If the value is to be set, (HKEY, subkey) is opened with OPENRW.
              If no subkey is given (i.e., the value must be set in
              the already open key) this key must be opened with OPENRW
              otherwise the action will fail!
    """
    try:
        # the actions DeleteValue, QueryValueEx and SetValueEx raise
        # the 'error' exception if they fail
        if value in (None, EXISTS):
            key = not subkey and hkey or Key(hkey, subkey)
            ikey = int(key)
            if value:
                QueryValueEx(ikey, name)
            else:
                return _reg2py(QueryValueEx(ikey, name))
        else:
            key = not subkey and hkey or Key(hkey, subkey, OPENRW)
            ikey = int(key)
            if value is DELETE:
                DeleteValue(ikey, name)
            else:
                if value is CREATE:
                    value = ''
                # _py2reg raises an error exception if the input is not
                # valid
                value, kind = _py2reg(value)
                SetValueEx(ikey, name, 0, kind, value)
    except (error, TypeError), why:
        if __verbose__:
            print "Value(", `hkey`, `subkey`, `name`, `value`, "):", str(why)
        value = None
    return value

def Values(hkey, subkey = '', action = None):
    """Values(HKEY, subkey) --> list

        Return a list of (name, value) tuples in the given (HKEY, subkey)
        If action is DELETE then all the values will be deleted.
    """
    if action is DELETE:
        return DELETE in [Value(hkey, subkey, name, DELETE)
                            for name, value in Values(hkey, subkey)
                         ] and DELETE or None
                         # DELETE for success, None for failure
    try:
        key = not subkey and hkey or Key(hkey, subkey)
        ikey = int(key)
        return [(name, _reg2py((value, kind)))
                for name, value, kind in
                    [EnumValue(ikey, i)
                        for i in range(QueryInfoKey(ikey)[1])
                    ]
               ]
    except (error, TypeError), why:
        if __verbose__:
            print "Values(", `hkey`, `subkey`, "):", str(why)
        return []



