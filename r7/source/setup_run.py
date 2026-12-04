"""Structured input grammar and public vocabulary from the frozen table adapter."""
import re, json, hashlib
from pathlib import Path
import os
PATTERN=re.compile(r"For (unit|group) ([A-Za-z]+), after ([012]) links, ([A-Za-z]+) equals ([0-9]+) units\.")
ALIASES={"price":"price","cost":"price","weight":"weight","mass":"weight"}
TAGS={"north","south","east","west"}
ROOT=Path(os.environ.get("R7_PARAMETER_ROOT", Path(__file__).resolve().parent))

def parse(text):
    m=PATTERN.fullmatch(text)
    if not m:
        raise ValueError("Unsupported claim grammar in fixed panel")
    kind,entity,hops,attr,value=m.groups()
    return kind,entity.lower(),int(hops),ALIASES.get(attr.lower(),attr.lower()),int(value)

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()

def rank(s):
    return digest("table-transfer-20261105-a|"+s)
