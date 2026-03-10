import os, sys
import logging

logger = logging.getLogger(__package__)

import openpyxl

def mangle_sheet_name(sheet_name):
    "Sheet names cannot be longer than 31 chars"
    return sheet_name[:31]

def cells_in_range(range):
    for row in range:
        for cell in row:
            yield cell

ROWSET_SIZE = 1000
def xlsx(data_iterator, spreadsheet_filepath, optimised=False, rowset_size=ROWSET_SIZE):
    """xlsx - put a dataset to an xlsx spreadsheet

    Parameters:
        an iterator which will supply [(Sheet Name, [Column Names / Types], [Rows]), ...]
        spreadsheet_filepath - full path to a spreadsheet
    """

    wb = openpyxl.Workbook(write_only=optimised)
    for n_sheet, (sheet_name, headers, rowset) in enumerate(data_iterator):
        #
        # Create a new sheet to hold the rowset. Use the sheet name supplied,
        # adjusted as necessary to meet the constraints of Excel sheet names,
        # or create a default one if none is supplied.
        #
        if sheet_name:
            sheet_name = mangle_sheet_name(sheet_name)
        else:
            sheet_name = u"Sheet %d" % n_sheet
        ws = wb.create_sheet(title=sheet_name)
        ws.set_printer_settings(ws.PAPERSIZE_A4 , "landscape")
        yield "%s... " % sheet_name

        #
        # Write a single row containing the headers
        # Make the headers bold and freeze panes below that row
        #
        header_names = [name for name, type in headers]
        if optimised:
            ws.append(header_names)
        else:
            header_range = ws["A1":ws.cell(row=1, column=len(header_names)).coordinate]
            for cell, header_name in zip(cells_in_range(header_range), header_names):
                cell.value = header_name
                cell.font = openpyxl.styles.Font(bold = True)
                cell.fill = openpyxl.styles.PatternFill("solid", fgColor="ffffff80")
            ws.freeze_panes = "A2"
        yield "%s headers..." % sheet_name

        #
        # Append each row to the bottom of the sheet
        #
        n_row = 0
        for n_row, row in enumerate(rowset, 1):
            if n_row % rowset_size == 0:
                yield "%s row %d" % (sheet_name, n_row)
            ws.append(list(row))
        yield "%s %d rows" % (sheet_name, n_row)

    wb.save(filename=spreadsheet_filepath)
