from __future__ import with_statement
import os, sys

import core
import topological_sort

TYPE_OBJECTS = {
  "C" : "CONSTRAINT",
  "D" : "CONSTRAINT",
  "F" : "CONSTRAINT",
  "FN" : "FUNCTION",
  "P" : "PROCEDURE",
  "PK" : "CONSTRAINT",
  "S" : "TABLE",
  "TR" : "TRIGGER",
  "U" : "TABLE",
  "UQ" : "CONSTRAINT",
  "V" : "VIEW"
}

OBJECTS_SQL = """
SELECT
  id = obj.object_id,
  type = RTRIM (obj.type),
  objschema = sch.name,
  obj.name
FROM
  sys.objects AS obj
JOIN sys.schemas AS sch ON
  sch.schema_id = obj.schema_id
WHERE
  obj.type IN ('U', 'V', 'P', 'FN') AND
  obj.name LIKE ?
"""

DEPENDS_SQL = """
SELECT
  id = fke.parent_object_id,
  parobj.name,
  depends_on_id = fke.referenced_object_id,
  depends_on_name = depobj.name
FROM
  sys.foreign_keys AS fke
JOIN sys.objects AS parobj ON
  parobj.object_id = fke.parent_object_id
JOIN sys.objects AS depobj ON
  depobj.object_id = fke.referenced_object_id
WHERE
  fke.parent_object_id = ?
"""

def dependencies (db, pattern="%"):
  dependencies = []
  objects = dict ((row.id, row) for row in db.fetch (OBJECTS_SQL, pattern))
  for obj in objects.values ():
    if obj.type == 'U':
      dependencies.extend ((dep.depends_on_id, obj.id) for dep in db.fetch (DEPENDS_SQL, [obj.id]) if dep.depends_on_id != obj.id)
  
  for objid in topological_sort.sort (objects.keys (), dependencies):
    obj = objects[objid]
    yield TYPE_OBJECTS[obj.type], obj.objschema, obj.name
