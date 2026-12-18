import argparse
import json
import sys
from pathlib import Path
from incident_store import IncidentStore, IncidentNotFoundError, InvalidStatusError, InvalidSeverityError, BlankFieldError, InvalidNoteError

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', required=True, help='Database path')
    subparsers = parser.add_subparsers(dest='command', required=True)
    
    # init command
    init_parser = subparsers.add_parser('init')
    
    # add command
    add_parser = subparsers.add_parser('add')
    add_parser.add_argument('--title', required=True)
    add_parser.add_argument('--service', required=True)
    add_parser.add_argument('--severity', required=True, choices=['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'])
    
    # list command
    list_parser = subparsers.add_parser('list')
    list_parser.add_argument('--status', choices=['OPEN', 'INVESTIGATING', 'RESOLVED'])
    list_parser.add_argument('--service')
    
    # show command
    show_parser = subparsers.add_parser('show')
    show_parser.add_argument('id', type=int)
    
    # transition command
    transition_parser = subparsers.add_parser('transition')
    transition_parser.add_argument('id', type=int)
    transition_parser.add_argument('status', choices=['OPEN', 'INVESTIGATING', 'RESOLVED'])
    
    # note command
    note_parser = subparsers.add_parser('note')
    note_parser.add_argument('id', type=int)
    note_parser.add_argument('--text', required=True)
    
    # history command
    history_parser = subparsers.add_parser('history')
    history_parser.add_argument('id', type=int)
    
    # summary command
    subparsers.add_parser('summary')
    
    args = parser.parse_args()
    
    db_path = Path(args.db)
    store = IncidentStore(db_path)
    
    try:
        if args.command == 'init':
            store.init_db()
            print(json.dumps({'status': 'initialized'}))
        elif args.command == 'add':
            incident = store.create_incident(args.title, args.service, args.severity)
            print(json.dumps(incident))
        elif args.command == 'list':
            incidents = store.list_incidents(args.status, args.service)
            print(json.dumps(incidents))
        elif args.command == 'show':
            incident = store.get_incident(args.id)
            print(json.dumps(incident))
        elif args.command == 'transition':
            incident = store.transition_incident(args.id, args.status)
            print(json.dumps(incident))
        elif args.command == 'note':
            note = store.add_note(args.id, args.text)
            print(json.dumps(note))
        elif args.command == 'history':
            events = store.get_history(args.id)
            print(json.dumps(events))
        elif args.command == 'summary':
            summary = store.get_summary()
            print(json.dumps(summary))
    except (IncidentNotFoundError, InvalidStatusError, InvalidSeverityError,
            BlankFieldError, InvalidNoteError) as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
