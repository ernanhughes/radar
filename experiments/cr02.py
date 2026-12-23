"""Bounded local-only RADAR-CR-02 retrieval proxy. Python standard library."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import random
import re
import sqlite3
import time

SEED = 20261223
K = 5
ID = re.compile(r"\b[A-Z][A-Z0-9]{2,}(?:-[A-Z0-9]+)+\b")
WORD = re.compile(r"[\w]+", re.UNICODE)
MARKER = re.compile(r"\b(?:approved|rejected|decided|blocked|superseded|must not|do not)\b", re.I)


def identifiers(text):
    return frozenset(x for x in ID.findall(text) if any(c.isdigit() for c in x.split('-', 1)[1]))


@dataclass(frozen=True)
class Message:
    id: int
    thread: int
    ts: int
    thread_updated: int
    role: str
    digest: str
    words: frozenset
    identifiers: frozenset
    marker: bool
    length: int


def message(row):
    i, thread, ts, updated, role, digest, text = row
    return Message(i, thread, ts, updated, role, digest, frozenset(WORD.findall(text.lower())),
                   identifiers(text), bool(MARKER.search(text)), len(text))


def file_state(path):
    for suffix in ('-wal', '-shm', '-journal'):
        if Path(str(path) + suffix).exists():
            raise RuntimeError('Archive journal/SHM exists; use a quiescent snapshot.')
    s = path.stat()
    return (s.st_size, s.st_mtime_ns, s.st_ino)


def load(path):
    before = file_state(path)
    conn = sqlite3.connect(path.resolve().as_uri() + '?mode=ro&immutable=1', uri=True)
    try:
        conn.execute('PRAGMA query_only=ON')
        rows = conn.execute('''SELECT i.id, i.thread_id, i.created_at_ms, t.updated_at_ms,
            i.role, i.content_hash, i.text FROM items i JOIN threads t ON t.id=i.thread_id
            WHERE ((i.role='user' AND i.kind='message') OR (i.role='assistant' AND i.kind='final_answer'))
              AND i.created_at_ms > 0 AND t.updated_at_ms >= i.created_at_ms
              AND i.redaction_count=0 AND i.content_hash IS NOT NULL AND length(i.text) BETWEEN 1 AND 12000
              AND NOT EXISTS (SELECT 1 FROM item_revisions r WHERE r.item_id=i.id)
            ORDER BY i.created_at_ms,i.id''')
        messages = [message(row) for row in rows]
    finally:
        conn.close()
    if before != file_state(path):
        raise RuntimeError('Archive changed during read; discard results.')
    return messages, before


def select_queries(messages):
    first = {}
    for m in sorted(messages, key=lambda x: (x.ts, x.id)):
        if m.role == 'user' and 40 <= m.length <= 4000 and m.identifiers:
            first.setdefault(m.thread, m)
    population = sorted(first.values(), key=lambda x: x.id)
    return random.Random(SEED).sample(population, min(40, len(population))), len(population)


def eligible(query, messages):
    unique = {}
    for m in messages:
        if m.thread != query.thread and m.ts < query.ts and m.thread_updated < query.ts:
            old = unique.get(m.digest)
            if old is None or (m.ts, m.id) > (old.ts, old.id):
                unique[m.digest] = m
    return list(unique.values())


def rank(query, pool):
    lexical = []
    for m in pool:
        overlap = len(query.words & m.words)
        if overlap:
            score = overlap / len(query.words | m.words)
            lexical.append((m, score))
    return {
        'random': random.Random(SEED + query.id).sample(sorted(pool, key=lambda m: m.id), min(K, len(pool))),
        'recency': sorted(pool, key=lambda m: (-m.ts, m.id))[:K],
        'lexical': [m for m, score in sorted(lexical, key=lambda x: (-x[1], x[0].id))[:K]],
        'decision_proxy': [m for m, score in sorted(lexical, key=lambda x: (-x[1]*(1.25 if x[0].marker else 1), x[0].id))[:K]],
    }


def run(messages):
    queries, population = select_queries(messages)
    receipts = []
    for q in queries:
        pool = eligible(q, messages)
        positives = {m.id for m in pool if q.identifiers & m.identifiers}
        methods = {}
        for name, result in rank(q, pool).items():
            checks = len({m.id for m in result}) == len(result) and all(
                m.thread != q.thread and m.ts < q.ts and m.thread_updated < q.ts and m.digest for m in result)
            if not checks:
                raise AssertionError('Invalid source/cutoff reference')
            methods[name] = {'selected': len(result), 'matches': sum(m.id in positives for m in result),
                             'ids': [m.id for m in result], 'structural_check': True}
        receipts.append({'query_id': q.id, 'pool': len(pool), 'positives': len(positives), 'methods': methods})
    return receipts, population


def summarize(receipts):
    n = len(receipts)
    opportunities = [r for r in receipts if r['positives']]
    result = {'queries': n, 'opportunity_queries': len(opportunities),
              'candidate_pool_min': min((r['pool'] for r in receipts), default=0),
              'candidate_pool_max': max((r['pool'] for r in receipts), default=0), 'methods': {}}
    if not n:
        return result
    for name in receipts[0]['methods']:
        rows = [r['methods'][name] for r in receipts]
        total, matches = sum(r['selected'] for r in rows), sum(r['matches'] for r in rows)
        result['methods'][name] = {
            'precision_at_5_fixed_slots': matches / (n*K),
            'recall_positive_queries': sum(r['methods'][name]['matches']/r['positives'] for r in opportunities)/len(opportunities) if opportunities else None,
            'hit_rate_all': sum(r['matches']>0 for r in rows)/n,
            'hit_rate_positive_queries': sum(r['methods'][name]['matches']>0 for r in opportunities)/len(opportunities) if opportunities else None,
            'nonmatch_fraction_of_emitted': (total-matches)/total if total else None,
            'unfilled_slots': n*K-total,
            'emitted': total,
            'structural_passes': sum(r['selected'] for r in rows if r['structural_check']),
            'zero_result_queries': sum(r['selected']==0 for r in rows),
        }
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive', type=Path, default=Path(r'C:\Projects\history\var\history.sqlite'))
    args = p.parse_args()
    started = time.perf_counter()
    messages, archive_state = load(args.archive)
    loaded = time.perf_counter()
    receipts, population = run(messages)
    stats = summarize(receipts)
    stats.update({'protocol': 'RADAR-CR-02-v1', 'eligible_messages': len(messages),
                  'eligible_query_threads': population, 'archive_size_bytes': archive_state[0],
                  'archive_identity_sha256': hashlib.sha256(json.dumps([(m.id,m.thread,m.ts,m.thread_updated,m.digest) for m in messages], separators=(',',':')).encode()).hexdigest(),
                  'load_seconds': round(loaded-started,3), 'rank_seconds': round(time.perf_counter()-loaded,3),
                  'inference_requests': 0, 'inference_expenditure_usd': 0})
    # Row IDs are only retained in the ignored local receipt; never export text.
    out = Path(__file__).parent / 'local-results'
    out.mkdir(exist_ok=True)
    (out/'cr02-receipts.json').write_text(json.dumps(receipts, indent=2), encoding='utf-8')
    print(json.dumps(stats, indent=2))


if __name__ == '__main__':
    main()
