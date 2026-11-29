"""Run from repository root: python -m scripts.database.backup backup|restore SOURCE DESTINATION."""
import argparse
from database.recovery import copy_database

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=["backup","restore"])
    parser.add_argument("source")
    parser.add_argument("destination")
    args=parser.parse_args()
    copy_database(args.source,args.destination,restore=args.mode=="restore")
    print("Verified copy created. Keep it private.")
if __name__=="__main__": main()
