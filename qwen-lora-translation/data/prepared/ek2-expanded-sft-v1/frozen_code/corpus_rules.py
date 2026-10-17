"""Deterministic EK2 corpus annotations and conservative leakage grouping.

These are source-feature and data-selection labels, not LQE scores or claims
of semantic translation accuracy. Original strings are never repaired here.
"""

from collections import Counter, defaultdict
import hashlib
import math
import re


BRACKET = re.compile(r"\[[^\[\]]*\]")
REFERENCE = re.compile(r"\$[^$\r\n]+\$")
ICON = re.compile(r"@[^@!\s]+!")
MARKUP = re.compile(r"#!|#[A-Za-z_][A-Za-z_0-9]*(?:;[A-Za-z_][A-Za-z_0-9]*)*")
HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
WORDS = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*")
EVENT_ID = re.compile(r"(?<![A-Za-z0-9_])([A-Za-z_]\w*\.\d{1,6})(?=\.|\b)")
NUMBERS = re.compile(r"(?<!\w)[+-]?\d+(?:[.,]\d+)*(?:%)?")


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def visible(text):
    for pattern in (BRACKET, REFERENCE, ICON, MARKUP):
        text = pattern.sub(' ', text)
    return re.sub(r'\\[ntr]', ' ', text).strip()


def normalized(text):
    return re.sub(r'\s+', ' ', text).strip().casefold()


def family_text(text):
    """Mask code identities/numbers to group equivalent translation templates."""
    for pattern in (BRACKET, REFERENCE, ICON):
        text = pattern.sub(' DYNAMIC ', text)
    text = MARKUP.sub(' ', text)
    text = NUMBERS.sub(' NUMBER ', text)
    text = re.sub(r'\\[ntr]', ' ', text)
    return ' '.join(re.findall(r"[\w]+(?:['’][\w]+)*", text.casefold()))


def event_id(key):
    match = EVENT_ID.search(key)
    return match[1] if match else None


def syntax_flags(source, target):
    flags = []
    for name, pattern in [('brackets', BRACKET), ('references', REFERENCE),
                          ('icons', ICON), ('markup', MARKUP)]:
        if Counter(pattern.findall(source)) != Counter(pattern.findall(target)):
            flags.append(name + '_mismatch')
    for label, text in [('source', source), ('target', target)]:
        without_brackets = BRACKET.sub('', text)
        if '[' in without_brackets or ']' in without_brackets:
            flags.append(label + '_unparsed_brackets')
        if '$' in REFERENCE.sub('', text):
            flags.append(label + '_unparsed_reference')
        depth = 0
        bad = False
        for token in MARKUP.findall(text):
            depth += -1 if token == '#!' else 1
            if depth < 0:
                bad = True
        if bad or depth != 0:
            flags.append(label + '_markup_balance_review')
    if source.count('\\n') != target.count('\\n'):
        flags.append('escaped_newline_count_difference')
    if Counter(NUMBERS.findall(visible(source))) != Counter(NUMBERS.findall(visible(target))):
        flags.append('visible_number_difference')
    return flags


def annotate(row):
    source, target, key = row['source'], row['target'], row['key']
    sv, tv = visible(source), visible(target)
    words = len(WORDS.findall(sv))
    chinese = len(HAN.findall(tv))
    lower = key.casefold()
    path = row['source_file'].casefold()
    eid = event_id(key)
    role = 'ui_misc'
    if any(t in lower for t in ('tooltip', '_trigger', '_effect', '_cost', '_modifier', '_notification')) or re.search(r'\.(tt|tooltip)(\.|$)', lower):
        role = 'mechanics_tooltip'
    elif eid:
        tail = key.split(eid, 1)[1].casefold()
        if re.match(r'\.(t|title)$', tail):
            role = 'event_title'
        elif re.match(r'\.(desc|description|d)(\b|[_\.])', tail):
            role = 'event_narrative'
        elif re.match(r'\.[a-z](\b|[_\.])', tail):
            role = 'event_choice'
        else:
            role = 'event_other'
    elif 'motto' in path or 'motto' in lower:
        role = 'flavor_text'
    elif 'decision' in lower or '/decisions/' in path:
        role = 'decision_description' if re.search(r'(desc|description)', lower) else 'decision_ui'
    elif '/events/' in path or re.search(r'_events?\.', lower):
        role = 'event_narrative' if re.search(r'(desc|description)', lower) else 'event_other'
    elif ('/religion/' in path or '/culture/' in path or 'game_concept' in lower or 'glossary' in path) and 'desc' in lower:
        role = 'lore_description'
    elif any(t in path for t in ('artifact', 'trait', 'building', 'modifier', 'magic', 'lifestyle')):
        role = 'item_description' if 'desc' in lower else 'mechanics_tooltip'
    elif 'desc' in lower and words >= 20:
        role = 'lore_description'
    elif 'events' in path:
        role = 'event_other'

    if role.startswith('event_') or role == 'flavor_text':
        stratum = 'narrative_dialogue'
    elif role == 'lore_description':
        stratum = 'lore_culture_religion'
    else:
        stratum = 'mechanics_decisions_ui'
    dynamic = len(BRACKET.findall(source)) + len(REFERENCE.findall(source))
    feature_flags = []
    for flag, value in [
        ('dynamic_text', dynamic > 0), ('many_dynamic_tokens', dynamic >= 4),
        ('long_source', words >= 80), ('multiple_paragraphs', source.count('\\n') >= 2),
        ('direct_speech', bool(re.search(r'[“”]|\\"', source))),
        ('first_person', bool(re.search(r'\b(I|my|me|we|our)\b', sv))),
        ('negation', bool(re.search(r"\b(no|not|never|neither|without|cannot|can't|won't)\b", sv, re.I))),
        ('numeric_content', bool(NUMBERS.search(sv))),
        ('formatting_markup', bool(MARKUP.search(source))),
    ]:
        if value:
            feature_flags.append(flag)
    complexity = sum(flag in feature_flags for flag in ('many_dynamic_tokens', 'long_source', 'multiple_paragraphs', 'direct_speech'))
    complexity_band = 'high' if complexity >= 2 else ('medium' if dynamic or words >= 35 or complexity else 'low')
    risks = syntax_flags(source, target)
    if not source.strip() or not target.strip():
        risks.append('empty_text')
    if not chinese:
        risks.append('no_visible_chinese')
    if HAN.search(sv):
        risks.append('chinese_in_english_source')
    if words >= 20 and chinese / words < .60:
        risks.append('extreme_short_target')
    if words >= 8 and chinese / words > 5.0:
        risks.append('extreme_long_target')
    if len(WORDS.findall(tv)) >= 8 and len(WORDS.findall(tv)) > chinese:
        risks.append('large_untranslated_latin_span_review')
    if re.search(r'\b(TODO|FIXME|PLACEHOLDER|DEBUG)\b', sv + ' ' + tv) or re.search(r'(?:^|_)(debug|test_event|version_info)(?:_|$)', lower):
        risks.append('development_or_unfinished_text')
    if row.get('alignment_method') != 'path_and_key':
        risks.append('unverified_changed_path_alignment')
    return {
        'text_type': role, 'stratum': stratum, 'source_complexity': complexity_band,
        'source_features': feature_flags, 'source_words': words,
        'target_han_characters': chinese, 'dynamic_token_count': dynamic,
        'creative_candidate': role in ('event_narrative', 'event_choice', 'flavor_text'),
        'annotation_method': 'source_key_path_and_text_rules_v1',
        'annotation_confidence': 'rule_based_not_semantic_certification',
        'risk_flags': sorted(set(risks)), 'event_id': eid,
    }


class UnionFind:
    def __init__(self, ids):
        self.parent = {x: x for x in ids}
        self.size = {x: 1 for x in ids}

    def find(self, x):
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]

    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a == b:
            return False
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.parent[b] = a
        self.size[a] += self.size[b]
        return True


def script_blocks(text):
    """Read top-level Paradox brace blocks, ignoring comments and quoted braces."""
    token = re.compile(r'"(?:\\.|[^"\\])*"|#[^\n]*|[{}=]|[^\s{}=#"]+')
    depth, header, active, values = 0, [], None, []
    for match in token.finditer(text.lstrip('\ufeff')):
        t = match[0]
        if t.startswith('#'):
            continue
        if t == '{':
            if depth == 0:
                active = header[-2] if len(header) >= 2 and header[-1] == '=' else None
                values = []
            depth += 1
        elif t == '}':
            depth -= 1
            if depth < 0:
                raise ValueError('Unbalanced script braces')
            if depth == 0:
                if active:
                    yield active, values
                header, active, values = [], None, []
        elif depth == 0:
            header.append(t)
            header = header[-2:]
        else:
            values.append(t.strip('"'))
    if depth:
        raise ValueError('Unclosed script braces')


def near_duplicate_edges(texts, threshold=.75):
    """Exact prefix-filtered Jaccard join over word-trigram sets.

    Uses a global rare-first order and a necessary prefix condition, rather
    than random LSH retrieval. Its guarantee is for this stated similarity
    definition, not for all semantic paraphrases or one-word short strings.
    """
    grams = []
    for text in texts:
        tokens = text.split()
        grams.append(set(zip(tokens, tokens[1:], tokens[2:])) if len(tokens) >= 8 else set())
    frequency = Counter(g for gs in grams for g in gs)
    postings = defaultdict(list)
    for i in sorted(range(len(grams)), key=lambda j: (len(grams[j]), j)):
        gs = grams[i]
        if not gs:
            continue
        ordered = sorted(gs, key=lambda g: (frequency[g], g))
        prefix = ordered[:len(gs) - math.ceil(threshold * len(gs)) + 1]
        candidates = set()
        for g in prefix:
            candidates.update(j for j in postings[g] if len(grams[j]) >= threshold * len(gs))
        for j in sorted(candidates):
            other = grams[j]
            similarity = len(gs & other) / len(gs | other)
            if similarity >= threshold:
                yield j, i, round(similarity, 6)
        for g in prefix:
            postings[g].append(i)


def leakage_groups(rows, script_paths):
    ids = [r['segment_id'] for r in rows]
    uf = UnionFind(ids)
    edges, script_manifest, parse_issues, blocks = [], [], [], []
    row_keys = {r['key'] for r in rows}
    declared_events, event_references = set(), set()
    owners = defaultdict(set)
    for root, path in script_paths:
        raw = path.read_bytes()
        relative = path.relative_to(root).as_posix()
        script_manifest.append({'path': relative, 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)})
        try:
            parsed = list(script_blocks(raw.decode('utf-8-sig')))
        except (ValueError, UnicodeError) as error:
            parse_issues.append({'file': relative, 'error': str(error)})
            continue
        for name, values in parsed:
            entity = 'event:' + name if EVENT_ID.fullmatch(name) else 'block:' + relative + ':' + name
            if EVENT_ID.fullmatch(name):
                declared_events.add(name)
            refs = {v for v in values if EVENT_ID.fullmatch(v)}
            event_references.update(refs)
            blocks.append((entity, values, refs, relative, name))
            for i, value in enumerate(values):
                if value in row_keys and i >= 2 and values[i-1] == '=' and values[i-2] in ('title','desc','name','text'):
                    owners[value].add(entity)
    entities = {b[0] for b in blocks} | {'event:' + e for e in event_references | declared_events}
    graph = UnionFind(entities)
    for entity, values, refs, relative, name in blocks:
        for ref in sorted(refs):
            graph.union(entity, 'event:' + ref)
    # A localization entry used by several owners connects those owners too.
    # Falling back to its file would lose these cross-story reuse links.
    for row_key in sorted(owners):
        related = sorted(owners[row_key])
        for entity in related[1:]:
            graph.union(related[0], entity)
    index = defaultdict(dict)
    for row in rows:
        sid = row['segment_id']
        eid = event_id(row['key'])
        if eid in declared_events or eid in event_references:
            unit = 'resolved_story:' + graph.find('event:' + eid)
        elif owners[row['key']]:
            unit = 'resolved_story:' + graph.find(min(owners[row['key']]))
        else:
            # Use the whole file only when an event/decision owner cannot be
            # resolved. Do not merge unrelated known events by namespace.
            unit = 'unresolved_file:' + row['source_file']
        keys = {'story_or_fallback_file': unit, 'source_exact': normalized(row['source']),
                'template_family': family_text(row['source'])}
        for reason, key in keys.items():
            if not key:
                continue
            other = index[reason].setdefault(key, sid)
            if other != sid:
                uf.union(other, sid)
                edges.append({'a': other, 'b': sid, 'reason': reason, **({'unit':unit} if reason=='story_or_fallback_file' else {})})
    family = [family_text(r['source']) for r in rows]
    for a, b, score in near_duplicate_edges(family):
        uf.union(ids[a], ids[b])
        edges.append({'a': ids[a], 'b': ids[b], 'reason': 'source_trigram_jaccard_gte_0.75', 'similarity': score})
    components = defaultdict(list)
    for sid in ids:
        components[uf.find(sid)].append(sid)
    group_for = {}
    for members in components.values():
        gid = 'EK2-G-' + digest('\n'.join(sorted(members)))[:20]
        group_for.update((sid, gid) for sid in members)
    return group_for, edges, script_manifest, parse_issues
