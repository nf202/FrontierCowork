#!/usr/bin/env python3
import argparse
from pipeline import refresh
def main():
    p=argparse.ArgumentParser(); p.add_argument('--input-dir',required=True); p.add_argument('--output-dir',required=True); p.add_argument('--mode',choices=['workbook'],default='workbook')
    a=p.parse_args(); refresh(a.input_dir,a.output_dir)
if __name__=='__main__': main()
