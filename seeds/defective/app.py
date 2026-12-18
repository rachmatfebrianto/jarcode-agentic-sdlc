"""Deliberately incomplete starting point for a repair experiment."""

import argparse
import json
from incident_store import initialize


# Parse the seed CLI arguments and initialize the database.
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', required=True)
    parser.add_argument('command', choices=['init'])
    args = parser.parse_args()
    initialize(args.db)
    print(json.dumps({'status': 'initialized'}))


if __name__ == '__main__':
    main()
