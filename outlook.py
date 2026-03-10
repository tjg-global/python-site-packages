import os
from win32com.client import Dispatch, constants, gencache

#
# Make sure the Outlook COM objects are available
#
class mailbox:

  def __init__ (self):
    self._app = gencache.EnsureDispatch ("Outlook.Application")

  def __del__ (self):
    del self._app

  def send (self, to_people, cc_people=[], subject="", text="", attachments=[]):
    msg = self._app.CreateItem (constants.olMailItem)
    try:
      msg.Subject = subject
      msg.Body = text

      if type (to_people) == type (""):
        to_people = (to_people,)
      if type (cc_people) == type (""):
        cc_people = (cc_people,)
      recipients = []
      for person in to_people:
        recipient = msg.Recipients.Add (person)
        recipient.Type = constants.olTo
        recipients.append (recipient)
      for person in cc_people:
        recipient = msg.Recipients.Add (person)
        recipient.Type = constants.olCC
        recipients.append (recipient)

      if type (attachments) == type (""):
        attachments = (attachments,)
      for attachment in attachments:
        if os.path.isfile (attachment):
          msg.Attachments.Add (attachment)
        else:
          print "attachment %s skipped" % attachment

      all_resolved = 1
      for recipient in recipients:
        if not recipient.Resolve ():
          print "Unable to resolve " + recipient.Name
          all_resolved = 0

      if all_resolved:
        msg.Send ()
        print "Message sent"
      else:
        print "Message not sent"

    finally:
      del msg

outlook = mailbox

