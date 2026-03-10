import logging
import threading
import time

class Unset (object):
  def __repr__ (self):
    return "<UNSET>"

UNSET = Unset ()

class Cache (object):

  DEFAULT_LIFETIME_SECS = 300
  DEFAULT_LOGGER = logging.getLogger ()

  def __init__ (self, default_lifetime_secs=UNSET, logger=UNSET):
    self.default_lifetime_secs = self.DEFAULT_LIFETIME_SECS if default_lifetime_secs is UNSET else default_lifetime_secs
    self.logger = self.DEFAULT_LOGGER if logger is UNSET else logger
    self._cache = {}
    self._timeouts = {}

  def __contains__ (self, key):
    return key in self._cache and self._timeouts.get (key, 0) >= time.time ()

  def set (self, key, value, lifetime_secs=UNSET):
    self.logger.debug ("set: key=%s, value=%s, lifetime_secs=%s", key, value, lifetime_secs)
    self._timeouts[key] = time.time () + (self.default_lifetime_secs if lifetime_secs is UNSET else lifetime_secs)
    self._cache[key] = value
    return value

  def get (self, key):
    self.logger.debug ("get: key=%s", key)
    if self._timeouts.get (key, 0) >= time.time ():
      return self._cache[key]
    else:
      raise KeyError

  def get_or_set (self, key, value, lifetime_secs=UNSET):
    self.logger.debug ("get_or_set: key=%s, value=%s, lifetime_secs=%s", key, value, lifetime_secs)
    try:
      return self.get (key)
    except KeyError:
      return self.set (key, value, lifetime_secs)

  def clear (self, key=None):
    self.logger.debug ("clear: key=%s", key)
    if key is None:
      self._cache.clear ()
      self._timeouts.clear ()
    else:
      if key in self._cache:
        self._cache.pop (key)
      if key in self._timeouts:
        self._timeouts.pop (key)

  def cache (self):
    self.logger.debug ("cache")
    return self._cache, self._timeouts

  def keys (self):
    self.logger.debug ("keys")
    return self._cache.keys ()

class ThreadedCache (Cache):

  def __init__ (self, default_lifetime_secs=UNSET, logger=UNSET):
    Cache.__init__ (self, default_lifetime_secs, logger)
    #
    # Lock needs to be re-entrant because
    # get_or_set calls set
    #
    self._lock = threading.RLock ()

  def set (self, key, value, lifetime_secs=UNSET):
    self.logger.debug ("ThreadedCache.set")
    with self._lock:
      return Cache.set (self, key, value, lifetime_secs)

  def get (self, key):
    self.logger.debug ("ThreadedCache.get")
    with self._lock:
      return Cache.get (self, key)

  def get_or_set (self, key, value, lifetime_secs=UNSET):
    self.logger.debug ("ThreadedCache.get_or_set")
    with self._lock:
      return Cache.get_or_set (self, key, value, lifetime_secs)

  def clear (self, key=None):
    self.logger.debug ("ThreadedCache.clear")
    with self._lock:
      return Cache.clear (self, key)

  def cache (self):
    self.logger.debug ("ThreadedCache.cache")
    with self._lock:
      return Cache.cache (self)

  def keys (self):
    self.logger.debug ("ThreadedCache.keys")
    with self._lock:
      return Cache.keys (self)
