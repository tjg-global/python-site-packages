import threading
import events
import Queue

class Thread (threading.Thread):
  """Extended thread with finishing mechanism built in"""

  def __init__ (self, name, snooze_interval=1):
    "Initialise the event which will stop the thread"
    threading.Thread.__init__ (self, name=name)
    self._stop_event = events.PythonEvent (name)
    self._snooze_interval = snooze_interval

  def finished (self):
    "Determine whether the thread has been stopped or not"
    return self._stop_event.is_set ()

  def snooze (self):
    "Sleep until the interval or until the thread is stopped"
    try:
      self._stop_event.wait (self._snooze_interval)
    except events.x_event_timeout:
      pass

  def start (self):
    "Start the thread"
    self._stop_event.reset ()
    threading.Thread.start (self)

  def finish (self):
    "Set the stop event and finish the thread"
    self._stop_event.set ()
    threading.Thread.join (self)

class QueuedThread (Thread):

  def __init__ (self, name, requests, results, snooze_interval=1):
    Thread.__init__ (self, name, snooze_interval)
    self.requests = requests
    self.results = results

  def get_request (self):
    try:
      requests = self.requests.get (block=0)
    except Queue.Empty:
      return None
    else:
      return request

  def put_result (self, result):
    self.results.put (result)

if __name__ == '__main__':
  import time
  import sys
  import random
  
  class test_thread (Thread):
    def run (self):
      for i in range (10):
        if self.finished ():
          break
        print i
        time.sleep (1)
        
  def main (args):
    t = test_thread ("test")
    t.start ()
    try:
      sleep_for = random.randint (1, 10)
      print "Sleeping for", sleep_for
      time.sleep (sleep_for)
    finally:
      t.finish ()
    print "Finished"

  main (sys.argv[1:])

