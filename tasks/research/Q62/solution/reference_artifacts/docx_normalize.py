#!/usr/bin/env python3
"""Normalize an existing DOCX OPC package while retaining related parts."""
import os, sys
from pathlib import Path
from docx import Document

p=Path(sys.argv[1]); tmp=Path(str(p)+'.normalized')
Document(str(p)).save(str(tmp))
os.replace(tmp,p)
