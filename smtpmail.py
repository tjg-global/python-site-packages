#!/usr/bin/env python

import os, sys
import smtplib
import mimetypes
from email import Encoders
from email.Message import Message
from email.MIMEBase import MIMEBase
from email.MIMEMultipart import MIMEMultipart
from email.MIMEText import MIMEText

import active_directory

import win32api

EXCHANGE_SERVER = "smtp"
SMTP_SERVER = EXCHANGE_SERVER

def get_email_address (username=None):
  user = active_directory.find_user (username)
  if user:
    addresses = getattr(user, "mail", None) or getattr(user, "proxyAddresses", None) or []
    if isinstance (addresses, basestring):
      addresses = [addresses]
    for address in addresses:
      if address.lower ().startswith ("smtp:"):
        smtp, address = address.split (":", 1)
      if address.lower ().endswith (("cbsoutdoor.co.uk", "exterionmedia.co.uk")):
        return user.displayName, address
    else:
      return username, username
  else:
    return username, username

def get_default_sender():
    _, address = get_email_address()
    return address

def get_default_recipients():
    _, address = get_email_address()
    return [address]

def smtp_session (server="smtp", username=None, password=None):
  session = smtplib.SMTP (server)
  if username:
    session.login (username, password)
  return session

def names_to_addresses (names, get_email_address):
  addresses = set ()
  for name in names:
    if name and '@' in name:
      addresses.add (name)
    else:
      addr_name, addr_email = get_email_address (name)
      addresses.add ("%s <%s>" % (addr_name, addr_email))
  return addresses

def simple_send (
  recipients,
  subject,
  message_text,
  attachments=[],
  sender=None,
  is_html=False,
  encoding="iso-8859-1"
):
  #
  # Note that the encoding variable only specifies what is claimed in the MIME header, but doesn't actually encode anything
  #
  recipients = recipients or get_default_recipients()
  sender = sender or get_default_sender()

  main_message = MIMEMultipart ()
  main_message.preamble = "You will not see this in a MIME-aware reader\r\n"
  main_message['From'] = sender
  main_message['To'] = ", ".join (recipients)
  main_message['Subject'] = subject

  if is_html:
    subtype = "html"
  else:
    subtype = "plain"
  message = MIMEText (message_text, subtype, encoding)
  main_message.attach (message)

  if type (attachments) != type ([]):
    attachments = [attachments]
  for filename in attachments:
    main_type, sub_type = mimetypes.guess_type (filename)
    message = MIMEBase (main_type, sub_type)
    message.set_payload (open (filename, "rb").read ())
    Encoders.encode_base64 (message)
    message.add_header ("Content-Disposition", "attachment", filename=os.path.basename (filename))
    main_message.attach (message)

  return smtp_session ().sendmail (sender, recipients or [], main_message.as_string ())

def send (
  recipients,
  subject,
  message_text,
  attachments=[],
  sender=None,
  envelope_sender=None,
  keep_sender_simple=0,
  cc=[],
  bcc=[],
  reply_to=None,
  is_html=0,
  session=None,
  encoding="iso-8859-1"
):
  #
  # Note that the encoding variable only specifies what is claimed in the MIME header, but doesn't actually encode anything
  #
  recipients = recipients or get_default_recipients()
  if type (recipients) == type (""):
    recipients = recipients.split (",")
  sender = sender or get_default_sender()

  if session:
    s = session
  else:
    s = smtp_session ()

  if keep_sender_simple:
    sender_name = sender_email = sender
  else:
    sender_name, sender_email = get_email_address (sender)
  if envelope_sender is None:
    envelope_sender = "%s <%s>" % (sender_name, sender_email)

  header_recipients = names_to_addresses (recipients, get_email_address)
  cc_recipients = names_to_addresses (cc, get_email_address)
  bcc_recipients = names_to_addresses (bcc, get_email_address)
  envelope_recipients = header_recipients | cc_recipients | bcc_recipients

  if len (envelope_recipients) == 0:
    raise RuntimeError ("No (valid) recipients")
  header_sender = envelope_sender
  email_subject = subject

  main_message = MIMEMultipart ()
  main_message.preamble = "You will not see this in a MIME-aware reader\r\n"
  main_message['From'] = sender_email
  main_message['To'] = ", ".join (header_recipients)
  if reply_to: main_message['Reply-To'] = reply_to
  main_message['Cc'] = ", ".join (cc_recipients)
  main_message['Bcc'] = ", ".join (bcc_recipients)
  main_message['Subject'] = email_subject

  if is_html:
    subtype = "html"
  else:
    subtype = "plain"
  message = MIMEText (message_text, subtype, encoding)
  main_message.attach (message)

  if type (attachments) != type ([]):
    attachments = [attachments]
  for filename in attachments:
    main_type, sub_type = mimetypes.guess_type (filename)
    message = MIMEBase (main_type, sub_type)
    message.set_payload (open (filename, "rb").read ())
    Encoders.encode_base64 (message)
    message.add_header ("Content-Disposition", "attachment", filename=os.path.basename (filename))
    main_message.attach (message)

  unsent_recipients = s.sendmail (envelope_sender, envelope_recipients, main_message.as_string ())

  #
  # If this is a temporary session, close it
  #
  if session is None:
    s.close ()

  return unsent_recipients

if __name__ == '__main__':
  sender, recipients, subject = sys.argv[1:4]
  message = sys.stdin.read ()
  send (recipients.split (","), subject, message, sender=sender)
