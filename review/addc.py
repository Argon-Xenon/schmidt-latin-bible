"""addc.py ID[,ID...] 'note'  -> append C decisions (before taken from items)   addc.py -u ID 'note'  -> uncertain"""
import sys, json
mode = 'C'; a = sys.argv[1:]
if a[0] in ('-u', '-c'): mode = 'U' if a[0] == '-u' else 'C'; a = a[1:]
it = {i['id']: i for f in ('items_123.json', 'items_names.json') for i in (json.load(open('/workspace/schmidt-latin-bible/review/' + f)) if __import__('os').path.exists('/workspace/schmidt-latin-bible/review/' + f) else [])}
with open('/workspace/schmidt-latin-bible/review/decisions.txt', 'a') as f:
    for i in a[0].split(','): f.write(f"{i}|{mode}|{it[i]['before']}||{a[1]}\n")
