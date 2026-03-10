from __future__ import  generators
import os, sys
import reg

import win32com.client

#
# Do enough to ensure constants are available
#
win32com.client.gencache.EnsureDispatch ("MAPI.Session")
constants = win32com.client.constants

try:
  import win32api
  USERNAME = win32api.GetUserName ()
except ImportError:
  import getpass
  USERNAME = getpass.getuser ()

try:
  import nt_domain
  DOMAIN = nt_domain.domain
except ImportError:
  DOMAIN = None

def session (profile="", fallback_to_dialog=1):
  """session - return a logged-on CDO session.

  profile - name of a predefined profile
  fallback_to_dialog - if unable to connect to an
   active session, present the profile-selection dialog

  Return: a logged-on session

  If the profile is given (typically from default_profile ()
   below) a new session is created from that profile. If
   the profile is not passed -- the default -- an
   attempt is made to attach to an existing session,
   falling back by default to presenting the dialog
   box of possible profiles if no session is active.

  eg
  import cdo
  session = cdo.session (cdo.default_profile ())

  or

  import cdo
  session = cdo.session ()
  """
  _session = win32com.client.gencache.EnsureDispatch ("MAPI.Session")

  #
  # If a profile is specified, use that; if not,
  #  attempt to hook into an existing session. If
  #  there isn't one, the system will fall back on
  #  displaying a dialog box.
  #
  if profile:
    _session.Logon (ProfileName=profile, NewSession=1)
  else:
    _session.Logon (NewSession=0, ShowDialog=fallback_to_dialog)
  return _session

def temporary_session (exchange_server, mailbox_name):
  """Create a temporary session. For me, the mailbox name
   is tim.golden - not sure how it's determined.
  """
  _session = win32com.client.gencache.EnsureDispatch ("MAPI.Session")
  _session.Logon (ProfileInfo="%s\n%s" % (exchange_server, mailbox_name))
  return _session

def default_profile ():
  """default profile - poke around in the registry to find the
   user's default profile.

  Return the user's default profile or a blank string
  """
  default_profile = reg.Value (
    reg.HKCU,
    ['Software', 'Microsoft', 'Windows NT', 'CurrentVersion', 'Windows Messaging Subsystem', 'Profiles'],
    'DefaultProfile'
  )
  if not default_profile:
    default_profile = reg.Value (
      reg.HKCU,
      ['Software', 'Microsoft', 'Windows Messaging Subsystem', 'Profiles'],
      'DefaultProfile'
    )
  if not default_profile:
    default_profile = ""
  return default_profile

def list_of (cdo_collection):
  for i in range (1, cdo_collection.Count + 1):
    yield cdo_collection[i]

def info_stores (session):
  """info_stores - generate a list of the session's info stores"""
  for i in range (1, session.InfoStores.Count + 1):
    yield session.InfoStores[i]

def folders (cdo_object):
  """folders - generate a list of "folders" under a given object
   within the CDO hierarchy.

  cdo_object - a CDO object: info store or folder

  If the object has a RootFolder, it is an info store whose
   RootFolder might contain messages; yield the RootFolder
   and finish.
  If the object has Folders, yield each of the folders in turn.

  eg
  import cdo
  session = cdo.session ()
  mailbox = session.InfoStores[1]
  root_folder = session.folders (mailbox)
  other_folders = session.folders (root_folder)
  """
  try:
    yield cdo_object.RootFolder
    return
  except AttributeError:
    try:
      folders = cdo_object.Folders
    except AttributeError:
      return
    else:
      for i in range (1, folders.Count + 1):
        yield folders[i]

def messages (folder):
  """messages - generate all the messages in a folder"""
  for i in range (1, folder.Messages.Count + 1):
    yield folder.Messages[i] or "Message %d" % i

def attachments (message):
  """attachments - generate all the attachments to a message"""
  for i in range (1, message.Attachments.Count + 1):
    yield message.Attachments[i]

def info_stores_by_name (session):
  """info_stores_by_name - return a dictionary of info stores keyed by name"""
  _info_stores = {}
  for info_store in info_stores (session):
    _info_stores[info_store.Name] = info_store
  return _info_stores

def folders_by_name (cdo_object):
  """folders_by_name - return a dictionary of folders keyed by name"""
  _folders = {}
  for folder in folders (cdo_object):
    _folders[folder.Name] = folder
  return _folders

def info_store (session, name):
  """info_store - return the session's info store with the matching name, or None"""
  return info_stores_by_name (session).get (name)

def folder (cdo_object, name):
  """folder - return the object's folder with the matching name, or None"""
  return folders_by_name (cdo_object).get (name)

def folder_by_path (relative_to, path):
  _folder = relative_to
  for folder_name in path:
    print "Looking in", _folder.Name
    _folder = folder (_folder, folder_name)
  return _folder
  
def dump_address_entry (entry):
  for i in win32com.client.constants.__dicts__[0].keys ():
    if i.startswith ("CdoPR_"):
      try: v = entry.Fields[getattr (win32com.client.constants, i)]
      except: v = "<unknown>"
      else: print i, "=>", v

def send (session, recipients, subject, message_text, attachments=[], sender=None):
  """send - send an email to a list of recipients, optionally
   adding attachments. This is supposed to mirror the same
   function in smtpmail.

   session - a logged-on CDO session
   recipients - either a comma-separated list of recipients or a
    Python list of recipients
   subject
   message_text
   attachments
  """
  message = session.Outbox.Messages.Add ()
  message.Subject = subject
  message.Text = message_text
  
  if sender:
    message.Sender.Name = sender

  #
  # Convert comma-separated string to true
  #  list if necessary.
  #
  if type (recipients) == type (""):
    recipients = recipients.split (",")
  for recipient in recipients:
    message_recipient = message.Recipients.Add ()
    message_recipient.Name = recipient
    message_recipient.Resolve ()

  #
  # Convert one attachment to a list of
  #  one if necessary.
  #
  if type (attachments) <> type ([]):
    attachments = [attachments]
  for filename in attachments:
    message.Attachments.Add (Name=filename, Type=win32com.client.constants.CdoFileData, Source=filename)

  message.Send ()

if __name__ == '__main__':
  import win32com.client
  session = win32com.client.gencache.EnsureDispatch ("MAPI.Session")
  session.Logon (default_profile ())

  for info_store in info_stores (session):
    print info_store.Name.encode ("utf-8", "ignore")

    for folder in folders (info_store):
      print 2 * " ", folder.Name.encode ("utf-8", "ignore")

      for message in messages (folder):
        print 4 * " ", message.Subject.encode ("utf-8", "ignore")
        
        for attachment in attachments (message):
          print 6 * " ", attachment.Name.encode ("utf-8", "ignore")


