import os, sys
import glob
import setuptools

setuptools.setup(
    name='python-site-packages',
    version='1.1',
    description='Exterion packages',
    author='Tim Golden',
    author_email='tim.golden@exterionmedia.co.uk',
    py_modules = [
        "cache", "csvlib",
        "error_handler",
        "ini",
        "loggingx",
        "magic7", "mssql",
        "report", "row",
        "sql", "sql2xllib", "smtpmail",
        "topological_sort",
        "watcher",
        "winprint",
        "xllib", "xlsxlib",
    ]
)
