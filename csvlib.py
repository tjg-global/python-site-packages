import os, sys
import csv
import logging
import tempfile

ROWSET_SIZE = 1000
def csvfile(data, csv_filepath=None, rowset_size=ROWSET_SIZE):
    """csvfile - put a dataset to an csv file

    Parameters:
        an iterator which will supply [Column Names], [Rows]
        csv_filepath - full path to a CSV file
    """
    if not csv_filepath:
        csv_filepath = tempfile.mktemp(".csv")

    headers, rowset = data
    with open(csv_filepath, "wb") as f:
        writer = csv.writer(f)
        #
        # Write a single row containing the headers
        #
        header_names = [name for name in headers]
        writer.writerow(header_names)
        yield "Headers..."

        #
        # Append each row to the bottom of the sheet
        #
        n_row = 0
        for n_row, row in enumerate(rowset, 1):
            if n_row % rowset_size == 0:
                yield "Row %d" % n_row
            writer.writerow(list(row))
        yield "%d rows" % n_row
