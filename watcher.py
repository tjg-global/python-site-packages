import threadingx
import Queue
import time

class Checker (threadingx.Thread):
  """Polling class which calls a series of handlers at intervals;
   the sleep period doesn't start until all handlers have completed,
   so a long-running handler will simply block the checker.
  """
  def __init__ (self, check_interval, handlers, result_queue, output, config):
    """Set up the checker

    check_interval is the number of seconds to wait between checks
    handlers is a sequence of functions, each of which has the signature:
     function (last_checked_at, config)
    result_queue is a Queue-like object on which data received
     from the handlers are pushed
    output is a function which may be called for output
    config is an arbitrary object which will be passed to the handlers
    """
    threadingx.Thread.__init__ (self, "Checker", check_interval)
    
    self.handlers = handlers
    self.result_queue = result_queue
    self.output = output
    self.config = config
    self.last_checked_at = time.time ()

  def run (self):
    while not self.finished ():
      for handler in self.handlers:
        for datum in handler (self.last_checked_at, self.config):
          self.result_queue.put (datum)

      self.last_checked_at = time.time ()
      self.snooze ()

    #
    # When the checker finishes, cause the
    #  processing queues to finish by pushing
    #  a None onto the first, which will then
    #  be passed on to each of the others.
    #
    self.output ("Checker finished")

class Processor (threadingx.Thread):
  """Thread-based class which consumes data from an input queue,
   decides whether or not to process it and either hands it on,
   altered or unaltered, to an output queue, or consumes it entirely.
  """

  def __init__ (self, name, request_queue, result_queue, handlers, output, config):
    """Set up the processor:

    name is the name to be given to the thread
    request_queue is the Queue-like object to be checked for
     incoming data
    result_queue is the Queue-like object on which outgoing data
     is to be pushed
    handlers is a sequence of functions with the signature
     function (data, config); the handlers are called in order
     and each receives the result of its predecessor. If one
     handler consumes the data (returns None) no further handlers
     are called. The final result is pushed onto the result queue.
    output is a function which can be called for trace output etc.
    config is an arbitrary object which will be passed to handlers
    """
    threadingx.Thread.__init__ (self, name, 10)
    
    self.request_queue = request_queue
    self.result_queue = result_queue
    self.handlers = handlers
    self.output = output
    self.config = config
    self.start ()

  def run (self):
    self.output (self.getName () + " started")
    while not self.finished ():
      try:
        data = self.request_queue.get_nowait ()
        #
        # Each handler in turn may process the
        #  data. It may choose to:
        # 1) Not handle the data at all; return the data unchanged
        # 2) Partly handle the data; return the modified data
        # 3) Handle the data completely; return None
        #
        for handler in self.handlers:
          data = handler (data, self.config)
          if data is None:
            break

        if data is not None:
          self.result_queue.put (data)

      except Queue.Empty:
        self.snooze ()

    self.output (self.getName () +  " finished")

class Output (threadingx.Thread):
  def __init__ (self, request_queue):
    threadingx.Thread.__init__ (self, "output")
    self.setDaemon (1)
    self.request_queue = request_queue
    self.start ()

  def run (self):
    while not self.finished ():
      text = self.request_queue.get ()
      print text

class Watcher:
  """Watcher - multithreaded general-purpose watcher of data / files / anything else.

  Typical use:
    watcher = Watcher (check_for_new_files, 5)
  """

  def __init__ (self, check_for_activity, check_interval, n_processors = 1, output_queue=None, config=None):
    """Set up the watcher:

    check_for_activity - a function taking two params: last_checked_at, config
     where last_checked_at is a mx.DateTime value representing the last time
     the check was run, and config is simply the config object passed when the
     class was instantiated. This is intended to contain things like a database handle
     and so on.

    check_interval - the number of secs between each check.
    HINT: You can set this up as an mx.DateTime.DateTimeDelta
     and then pass its [seconds] attribute.

    output_queue - optionally a Queue-like object (essentially, one with
     a put method) onto which objects are placed which are to be output.
     Typically, the default is acceptable, which is a Queue with a handler
     which simply pulls the objects off and prints them to stdout. However,
     it would be quite possible to have a Queue polled by a GUI front-end,
     or some other mechanism.

    config - simply an object which will be passed untouched around
     the various handlers. It is expected to be a loose class
     containing, say, database connections and other persistent objects.
    """

    #
    # Set up the output queue first so that
    #  the other threads can write to it
    #
    if output_queue:
      self.output_queue = output_queue
    else:
      self.output_queue = Queue.Queue ()
      Output (self.output_queue)

    ready_for_processing = Queue.Queue ()
    self.results = Queue.Queue ()

    self.activity_handlers = [check_for_activity]
    self.activity_checker = Checker (check_interval, self.activity_handlers, ready_for_processing, self._output, config)

    self.processing_handlers = []
    self.processors = []
    for i in range (n_processors or 1):
      self.processors.append (
        Processor (
          name = "processor-%d" % i,
          request_queue = ready_for_processing,
          result_queue = self.results,
          handlers = self.processing_handlers,
          output = self._output,
          config = config
        )
      )
    
  def _output (self, text):
    self.output_queue.put (text)

  def _do_nothing (self, data, config):
    return data

  def add_processing_handler (self, handler):
    self.processing_handlers.append (handler)

  def start (self):
    self._finished = 0
    self.activity_checker.start ()

  def finish (self):
    self.activity_checker.finish ()
    for p in self.processors:
      p.finish ()

if __name__ == '__main__':
  import os
  import stat
  import glob
  import sql

  def check_for_changed_files (last_checked_at, config):
    (dir,) = config
    check_for = os.path.join (dir, "in", "*")
    results = []
    for f in glob.glob (check_for):
      try:
        if os.stat (f)[stat.ST_MTIME] > last_checked_at:
          results.append (f)
      except:
        pass
    return results

  def preprocess_file (filename, config):
    return os.path.basename (filename)

  def process_file (filename, config):
    (dir,) = config
    os.rename (os.path.join (dir, "in", filename), os.path.join (dir, "out", filename))
    return filename

  def postprocess_file (filename, config):
    (dir,) = config
    filename2 = list (filename)
    filename2.reverse ()
    filename2 = ''.join (filename2)
    os.rename (os.path.join (dir, "out", filename), os.path.join (dir, "out", filename2))
    return filename2

  print "setting up..."
  w = Watcher (
    check_for_activity = check_for_changed_files,
    check_interval = 30,
    n_processors = 5,
    config = ("c:/temp",)
  )

  try:

    try:
      w.add_processing_handler (preprocess_file)
      w.add_processing_handler (process_file)
      w.add_processing_handler (postprocess_file)

      w.start ()
      while 1:
        try:
          result = w.results.get_nowait ()
          print result
        except Queue.Empty:
          pass
        time.sleep (0.1)

    except KeyboardInterrupt:
      pass

  finally:
    print "Waiting to finish..."
    w.finish ()
    print "Finished"

