"""Audit original principle cards, source provenance, conflicts and review evidence.

Source discovery is not approval. This command never executes source instructions.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'knowledge/principles.json'
STATES = ('proposed', 'reviewed', 'evaluated', 'approved', 'rejected', 'retired')
HEX = re.compile(r'^[a-f0-9]{64}$')


def read_json(path):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ValueError('duplicate JSON key: ' + k)
            result[k] = v
        return result
    p=Path(path)
    if p.stat().st_size>16*1024*1024:raise ValueError('knowledge input exceeds 16 MiB')
    result=json.loads(p.read_text(encoding='utf-8'), object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite number: ' + x)))
    def finite(value):
        if isinstance(value,float) and not math.isfinite(value):raise ValueError('nonfinite number')
        if isinstance(value,dict):
            for x in value.values():finite(x)
        elif isinstance(value,list):
            for x in value:finite(x)
    finite(result)
    return result


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def principle_hash(card):
    """Every approval-relevant field is bound; state/evidence avoid circular hashing."""
    payload={k:v for k,v in card.items() if k not in ('state','evaluation')}
    return hashlib.sha256(json.dumps(payload,ensure_ascii=False,sort_keys=True,
                                    separators=(',',':'),allow_nan=False).encode('utf-8')).hexdigest()


def bound_file(root, record):
    name = record.get('path')
    if not isinstance(name, str) or not name or '\\' in name or ':' in name or Path(name).is_absolute() or '..' in Path(name).parts:
        raise ValueError('evidence paths must be relative canonical paths')
    base = Path(root).resolve()
    p = (base / name).resolve()
    if not p.is_relative_to(base) or p.relative_to(base).as_posix() != name or not p.is_file():
        raise ValueError('missing, escaped or aliased evidence file: ' + name)
    if not HEX.fullmatch(str(record.get('sha256', ''))) or file_hash(p) != record['sha256']:
        raise ValueError('stale evidence: ' + name)
    return p


def validate_card(card, evidence_root):
    if not isinstance(card, dict):
        raise ValueError('card must be an object')
    required = ('id', 'title', 'domains', 'trigger', 'instruction', 'exceptions',
                'negative_control', 'verification', 'key', 'value', 'sources', 'state', 'evaluation')
    if any(k not in card for k in required):
        raise ValueError('missing principle fields')
    if not re.fullmatch(r'[a-z][a-z0-9-]{2,79}', str(card['id'])):
        raise ValueError('invalid principle id')
    for k in ('title', 'trigger', 'instruction', 'negative_control', 'verification', 'key', 'value'):
        if not isinstance(card[k], str) or not card[k].strip():
            raise ValueError('empty principle field: ' + k)
    if not isinstance(card['domains'], list) or not card['domains'] or any(not isinstance(x, str) or not x for x in card['domains']):
        raise ValueError('domains must be nonempty strings')
    if not isinstance(card['exceptions'], list) or any(not isinstance(x, str) or not x for x in card['exceptions']):
        raise ValueError('exceptions must be strings')
    if card['state'] not in STATES:
        raise ValueError('unknown principle state')
    if not isinstance(card['sources'], list) or not card['sources']:
        raise ValueError('source provenance required')
    for source in card['sources']:
        if not isinstance(source, dict) or source.get('kind') not in ('first-party', 'paper', 'repository'):
            raise ValueError('invalid source kind')
        if source['kind'] != 'first-party':
            u = urlparse(str(source.get('url', '')))
            if u.scheme != 'https' or not u.netloc or u.username or u.password:
                raise ValueError('https source URL required')
            if not source.get('revision') or not source.get('license_status'):
                raise ValueError('revision and license status required')
        if not isinstance(source.get('scope'), str) or not source['scope'].strip():
            raise ValueError('source scope required')
    evaluation = card['evaluation']
    if card['state'] in ('evaluated', 'approved'):
        if not isinstance(evaluation, dict):
            raise ValueError('evaluation record required; sources are not performance evidence')
        for k in ('reviewer', 'decision_reason', 'corpus_sha256', 'protocol_sha256', 'principle_sha256', 'split'):
            if not isinstance(evaluation.get(k), str) or not evaluation[k].strip():
                raise ValueError('evaluation identity required: ' + k)
        if any(not HEX.fullmatch(evaluation[k]) for k in ('corpus_sha256', 'protocol_sha256','principle_sha256')):
            raise ValueError('invalid evaluation hash')
        if evaluation['principle_sha256']!=principle_hash(card):
            raise ValueError('principle changed after evaluation')
        report = read_json(bound_file(evidence_root, evaluation['report']))
        if report.get('corpus_sha256') != evaluation['corpus_sha256'] or report.get('protocol_sha256') != evaluation['protocol_sha256'] or report.get('split') != evaluation['split'] or report.get('principle_sha256')!=evaluation['principle_sha256']:
            raise ValueError('evaluation report identity mismatch')
        for k in ('independent_review', 'license_review', 'preservation_review'):
            review = evaluation.get(k)
            if not isinstance(review, dict) or review.get('status') not in ('PASS', 'FAIL', 'NOT_TESTED'):
                raise ValueError('explicit review evidence required: ' + k)
            bound_file(evidence_root, review)
        if card['state'] == 'approved':
            if any(evaluation[k]['status'] != 'PASS' for k in ('independent_review', 'license_review', 'preservation_review')):
                raise ValueError('approval requires passing review evidence')
            if report.get('decision') != 'PROMOTE' or report.get('status') != 'MEASURED':
                raise ValueError('approval requires measured promotion decision')
    return card


def audit(path=DEFAULT, evidence_root=None):
    path = Path(path)
    evidence_root = Path(evidence_root) if evidence_root is not None else path.parent
    data = read_json(path)
    if not isinstance(data, dict) or data.get('schema') != 1 or not isinstance(data.get('principles'), list):
        raise ValueError('invalid knowledge registry')
    seen = set()
    cards = []
    for record in data['principles']:
        card = validate_card(record, evidence_root)
        if card['id'] in seen:
            raise ValueError('duplicate principle id: ' + card['id'])
        seen.add(card['id'])
        cards.append(card)
    duplicates = []
    conflicts = []
    for i, a in enumerate(cards):
        for b in cards[i+1:]:
            if ' '.join(a['instruction'].casefold().split()) == ' '.join(b['instruction'].casefold().split()):
                duplicates.append([a['id'], b['id']])
            overlap = set(a['domains']) & set(b['domains']) or 'universal' in a['domains'] or 'universal' in b['domains']
            if overlap and a['key'] == b['key'] and a['value'] != b['value']:
                conflicts.append([a['id'], b['id']])
    return {'schema': 1, 'status': 'REVIEW_REQUIRED' if duplicates or conflicts else 'STRUCTURE_VALID',
            'principles': cards, 'counts': {s: sum(c['state'] == s for c in cards) for s in STATES},
            'exact_duplicates': duplicates, 'declared_conflicts': conflicts,
            'notice': 'Only structural and explicit key/value conflicts are detected. '
                      'Semantic conflicts, source truth, reviewer identity and efficacy require review; '
                      'hashes bind bytes, not authenticity.'}


def select(path=DEFAULT, domain='universal', budget=3000, include_proposed=False, evidence_root=None):
    if not isinstance(domain, str) or not domain or type(budget) is not int or not 100 <= budget <= 100000:
        raise ValueError('invalid domain or character budget')
    result = audit(path,evidence_root)
    accepted = {'approved'} | ({'proposed', 'reviewed', 'evaluated'} if include_proposed else set())
    eligible_ids={c['id'] for c in result['principles'] if c['state'] in accepted and (domain in c['domains'] or 'universal' in c['domains'])}
    conflict_ids = {x for pair in result['declared_conflicts'] if set(pair)<=eligible_ids for x in pair}
    cards = []
    omitted = []
    used = 0
    fingerprints = set()
    for card in result['principles']:
        reason = None
        fragment = f"{card['id']}: {card['instruction']}\nExceptions: {'; '.join(card['exceptions']) or 'None recorded.'}\n"
        fp = ' '.join(card['instruction'].casefold().split())
        if card['state'] not in accepted:
            reason = 'not approved'
        elif domain not in card['domains'] and 'universal' not in card['domains']:
            reason = 'outside domain'
        elif card['id'] in conflict_ids:
            reason = 'unresolved declared conflict'
        elif fp in fingerprints:
            reason = 'exact duplicate'
        elif used + len(fragment) > budget:
            reason = 'character budget'
        if reason:
            omitted.append({'id': card['id'], 'reason': reason})
        else:
            cards.append({'id': card['id'], 'state': card['state'], 'text': fragment})
            used += len(fragment)
            fingerprints.add(fp)
    return {'status': 'EXPERIMENTAL_SELECTION' if include_proposed else 'APPROVED_SELECTION',
            'selected': cards, 'omitted': omitted, 'characters': used,
            'notice': 'Advisory text selection only. User task and higher-priority instructions remain authoritative. '
                      'No selected text is executed or installed.'}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=('validate', 'list', 'select'))
    p.add_argument('--registry', type=Path, default=DEFAULT)
    p.add_argument('--evidence-root', type=Path)
    p.add_argument('--domain', default='universal')
    p.add_argument('--budget', type=int, default=3000)
    p.add_argument('--include-proposed', action='store_true')
    a = p.parse_args(argv)
    try:
        r = select(a.registry, a.domain, a.budget, a.include_proposed,a.evidence_root) if a.action == 'select' else audit(a.registry, a.evidence_root)
        if a.action == 'validate':
            r.pop('principles')
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 1 if r['status'] == 'REVIEW_REQUIRED' else 0
    except (ValueError, TypeError, KeyError, OSError) as e:
        print(str(e), file=sys.stderr)
        return 2
