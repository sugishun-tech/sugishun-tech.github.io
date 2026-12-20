#!/usr/bin/env python3
"""Rebuild entries.json using only Python 3's standard library."""
import argparse
import hashlib
import json
import re
import unicodedata
import urllib.request
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
REV = '21c9add13bc727d3a951361778e97e3ff7afd1ce'
URL = f'https://raw.githubusercontent.com/openscriptures/HebrewLexicon/{REV}/'
HASHES = {
    'HebrewStrong.xml': 'a628f4f89f8bdaf2483fd3faf1abc8653cc6717758dfc9f24beb7571d9bdd0c4',
    'LexicalIndex.xml': '8f7a605c58899d2f44430149c143c00903976e1e91232476677972a69e5bc85f',
    'BrownDriverBriggs.xml': '2b52658a4323d91674cda4090ab8b3ebddfff640f4f18143c28300e80b2c38f8',
}
LANG = '{http://www.w3.org/XML/1998/namespace}lang'
POS = dict(N='noun', Ng='noun', Np='name', V='verb', Ag='adjective',
           A='adjective', Ao='adjective', D='adverb', R='preposition',
           Tj='interjection', Pp='pronoun', Pd='pronoun', P='pronoun',
           Pi='pronoun', Pf='pronoun', Pr='pronoun', C='conjunction',
           T='particle', Ti='particle', Tm='particle', Td='particle')
POS.update({'R C': 'preposition', 'C?': 'conjunction'})

# Editorial choices for common queries, names, polysemy, and broken XML glosses.
# Preserve the biblical consonants even where another modern spelling is common.
GLOSSES = {
    1: 'father, ancestor', 10: 'destruction, ruin', 15: 'desire', 20: 'watermelon',
    24: 'ear of grain, Abib', 25: 'Abi-Gibeon, father of Gibeon', 26: 'Abigail',
    64: 'Abel-keramim', 68: 'stone', 92: 'band, bundle, bunch', 113: 'lord, master',
    120: 'human, man, mankind', 127: 'ground, soil, land', 136: 'Lord, Adonai',
    157: 'love, have affection for', 158: 'love, affection', 159: 'love, passion', 160: 'love',
    216: 'light', 251: 'brother, kinsman', 258: 'be sharp, unite', 259: 'one, single, first',
    310: 'after, behind', 340: 'be hostile to, hate', 341: 'enemy, foe',
    369: 'nothing, none, absence', 376: 'man, husband', 410: 'God, deity, mighty one',
    413: 'to, toward', 430: 'God, gods', 433: 'God, deity', 503: 'learn, teach', 517: 'mother',
    528: 'Amon', 530: 'faith, faithfulness, steadfastness', 539: 'believe, trust, confirm',
    543: 'amen, truly', 559: 'say, speak, utter', 571: 'truth, faithfulness, reliability',
    582: 'man, mortal', 672: 'Ephrath', 776: 'earth, land, country', 784: 'fire', 800: 'fire',
    802: 'woman, wife', 834: 'who, which, that', 835: 'happiness, blessedness, blessed',
    842: 'Asherah, sacred pole', 853: 'direct object marker', 854: 'with, beside',
    859: 'you, thou', 871: 'Atharim', 892: 'pupil of the eye', 922: 'emptiness, void',
    935: 'come, enter', 971: 'siege tower', 995: 'understand, discern',
    996: 'between, interval', 998: 'understanding, insight', 1004: 'house, home, household',
    1023: 'Beth-hammerhak', 1036: 'Beth-le-aphrah', 1037: 'Beth-millo', 1044: 'Beth-eked',
    1045: 'Beth-ashtaroth', 1121: 'son, child', 1125: 'Ben-abinadab', 1127: 'Ben-geber',
    1128: 'Ben-deker', 1133: 'Ben-hur', 1136: 'Ben-hesed', 1181: 'Baale-bamoth',
    1254: 'create, shape', 1285: 'covenant, alliance', 1288: 'bless, kneel', 1293: 'blessing',
    1318: 'trample down', 1320: 'flesh, body, meat', 1323: 'daughter',
    1369: 'strength, might, power', 1371: 'bald at the forehead', 1408: 'Gad, Fortune',
    1419: 'great, large, big', 1455: 'heal, cure', 1471: 'nation, people',
    1571: 'also, even, moreover', 1696: 'speak, talk', 1697: 'word, matter, thing',
    1818: 'blood', 1847: 'knowledge, perception', 1870: 'way, road, path',
    1897: 'meditate, murmur, utter', 1899: 'murmur, sound, moan', 1931: 'he, it',
    1961: 'be, become, happen', 1970: 'injure, wrong', 1991: 'wealth, abundance',
    2007: 'they, them', 2009: 'behold, look!', 2013: 'be silent, hush', 2051: 'Vedan, Dan',
    2052: 'Vaheb', 2116: 'crushed thing', 2233: 'seed, offspring, sowing',
    2254: 'bind, take a pledge, corrupt', 2279: 'joint, coupling', 2332: 'Eve',
    2334: 'Havoth-jair', 2378: 'vision', 2416: 'alive, living, life', 2421: 'live, stay alive',
    2451: 'wisdom, skill', 2480: 'snatch, catch', 2486: 'far be it!', 2543: 'donkey',
    2557: 'leaven, leavened food', 2567: 'take a fifth', 2580: 'grace, favor, charm',
    2617: 'kindness, steadfast love, mercy', 2665: 'search', 2769: 'peaks of Hermon',
    2794: 'craftsman, artisan', 2822: 'darkness', 2867: 'Hathath', 2894: 'sweep',
    2896: 'good, pleasant', 3003: 'Jabesh', 3027: 'hand, power', 3045: 'know, recognize',
    3050: 'Yah, Jah', 3066: 'in the language of Judah', 3068: 'YHWH, the LORD',
    3069: 'YHWH, GOD', 3070: 'The LORD will provide', 3071: 'The LORD is my banner',
    3072: 'The LORD is our righteousness', 3073: 'The LORD is peace', 3074: 'The LORD is there',
    3117: 'day, time', 3162: 'together, unity', 3328: 'Zehoar', 3374: 'fear, awe, reverence',
    3429: 'Josheb-basshebeth', 3442: 'Jeshua, Yeshua', 3444: 'salvation, deliverance, victory',
    3519: 'glory, honor, weight', 3548: 'priest', 3589: 'misfortune, calamity',
    3605: 'all, every, whole', 3651: 'so, thus, right', 3701: 'silver, money',
    3722: 'atone, cover, appease', 3736: 'clothe, wrap', 3820: 'heart, mind',
    3824: 'heart, mind', 3899: 'bread, food', 4016: 'genitals',
    4098: 'threshed grain, threshing', 4100: 'what?', 4128: 'measure, shake',
    4136: 'opposite, in front of', 4192: 'death, Muth-labben', 4194: 'death',
    4239: 'stroke, battering ram', 4297: 'perverted justice, distortion', 4299: 'yarn',
    4325: 'water, waters', 4397: 'angel, messenger', 4427: 'reign, become king',
    4428: 'king, ruler', 4438: 'kingdom, royalty, rule', 4480: 'from, out of',
    4501: 'lampstand, menorah', 4507: 'Meni, Fate', 4524: 'surroundings, divan',
    4540: 'covering', 4586: 'Meunite', 4687: 'commandment, command', 4693: 'Egypt',
    4710: 'hidden treasure', 4725: 'place, site', 4827: 'wickedness, mischief',
    4899: 'anointed one, Messiah', 4941: 'justice, judgment, law', 4994: 'please, now',
    5030: 'prophet, spokesman', 5046: 'tell, report, declare', 5175: 'serpent, snake',
    5196: 'Netaim', 5221: 'strike, smite', 5236: 'foreignness, foreigner',
    5315: 'soul, life, person', 5397: 'breath, spirit', 5411: 'temple servant, Nethinim',
    5414: 'give, put, set', 5432: 'measure, moderation', 5441: 'thicket', 5483: 'horse',
    5522: 'Sikkuth', 5545: 'forgive, pardon', 5554: 'Sela', 5567: 'appoint, mark out',
    5587: 'opinion, division', 5612: 'book, scroll, letter', 5674: 'pass over, cross',
    5750: 'still, again, yet', 5769: 'eternity, everlasting, long duration',
    5848: 'cover oneself, grow faint', 5853: 'Ataroth-addar', 5869: 'eye, spring',
    5878: 'En-harod', 5886: 'En-tannim, Dragon Well', 5892: 'city, town', 5898: 'City of Salt',
    5899: 'City of Palms', 5921: 'on, upon, above', 5966: 'sip, drink', 5971: 'people, nation',
    5975: 'stand, remain', 6080: 'throw dust, dust', 6086: 'tree, wood',
    6145: 'enemy, adversary', 6213: 'do, make, act', 6237: 'take a tenth, tithe',
    6272: 'be darkened, burn up', 6308: 'deliver, rescue', 6363: 'firstborn, firstling',
    6440: 'face, presence', 6576: 'spread out', 6664: 'righteousness, justice',
    6666: 'righteousness, justice', 6680: 'command, order', 6852: 'depart early, return',
    6918: 'holy, sacred', 6944: 'holiness, sacred thing', 7200: 'see, look',
    7218: 'head, chief, beginning', 7225: 'beginning, first', 7270: 'walk, spy out',
    7307: 'spirit, wind, breath', 7356: 'compassion, mercy', 7418: 'Ramoth-negeb',
    7451: 'evil, bad, harm', 7462: 'shepherd, tend, graze', 7585: 'Sheol, underworld',
    7650: 'swear, take an oath', 7676: 'Sabbath, day of rest', 7812: 'bow down, worship',
    7876: 'forget, neglect', 7944: 'fault, rashness', 7965: 'peace, welfare, completeness',
    7969: 'three, triad', 8033: 'there', 8034: 'name, reputation', 8057: 'joy, gladness',
    8064: 'heaven, heavens, sky', 8084: 'eighty', 8085: 'hear, listen, obey', 8121: 'sun',
    8376: 'mark out, designate', 8398: 'world, earth', 8416: 'praise, song of praise',
    8426: 'thanks, thanksgiving', 8437: 'oppressor', 8451: 'Torah, law, instruction',
    8478: 'under, beneath, instead of', 8487: 'Teman', 8600: 'dispersion', 8605: 'prayer',
    8615: 'hope, expectation, cord', 8637: 'teach to walk', 8672: 'nine',
}
TAGS = {2116: 'noun', 2794: 'noun', 4827: 'noun', 1181: 'name', 3070: 'name', 3074: 'name', 5432: 'noun',
        15: 'noun', 2007: 'pronoun', 2013: 'verb', 2416: 'adjective',
        2896: 'adjective', 4136: 'preposition', 6597: 'adverb', 8032: 'adverb'}
XLIT = {341: 'ʾōyēb', 2007: 'hēnnâ', 3068: 'YHWH', 3069: 'YHWH'}


def source(name, directory):
    if directory:
        data = (directory / name).read_bytes()
    else:
        with urllib.request.urlopen(URL + name, timeout=60) as stream:
            data = stream.read()
    if hashlib.sha256(data).hexdigest() != HASHES[name]:
        raise ValueError(f'{name} failed SHA-256 verification')
    root = ET.fromstring(data)
    for elem in root.iter():
        elem.tag = elem.tag.split('}')[-1]
    return root


def pointed(s):
    return re.sub('[\u0591-\u05af\u05bd]', '', unicodedata.normalize('NFC', s)).strip()


def consonants(s):
    return re.sub('[^א-ת]', '', s)


def brief(s):
    s = re.split(r'\. |\s*\((?:from |includ|by |2 Chronicles)', s)[0].strip(' .,:;')
    s = re.sub(r'\s+', ' ', s)
    return re.sub(r'\b(favour|honour|labour|colour|neighbour|saviour|armour|splendour)',
                  lambda m: m.group().replace('our', 'or'), s.replace('shew', 'show'))


def glosses(group, bdb, pos):
    """Keep lexical head glosses plus a few short, direct BDB glosses."""
    values = [brief(e.findtext('def')) for e in group]
    if pos != 'name':
        for e in group:
            item = bdb.get(e.find('xref').get('bdb'))
            if item is None:
                continue
            for d in item.findall('def'):
                s = brief(d.text or '')
                if re.fullmatch(r"[a-zA-Z]{3,18}(?:[- ][a-zA-Z]{2,12})?", s):
                    values.append(s)
    seen, output = set(), []
    for value in values:
        key = re.sub(r'^(an? |the |to )', '', value.lower())
        if not key or key in seen or key in {'and', 'the', 'itself', 'of', 'a', 'or', 'be'} and output:
            continue
        if len(output) >= 3 or (output and len(', '.join(output + [value])) > 42):
            break
        seen.add(key)
        output.append(value)
    return ', '.join(output)


def build(directory=None):
    strong = source('HebrewStrong.xml', directory)
    bdb = {e.get('id'): e for e in source('BrownDriverBriggs.xml', directory).iter('entry')}
    lex = source('LexicalIndex.xml', directory)
    index = defaultdict(list)
    for part in lex:
        if part.get(LANG) == 'heb':
            for e in part.findall('entry'):
                ref = e.find('xref')
                if ref is not None and ref.get('strong', '').isdigit():
                    index[ref.get('strong')].append(e)
    result = []
    for e in strong:
        code = e.get('id')
        n = int(code[1:])
        group = index[code[1:]]
        if e[0].get(LANG) == 'arc' or (not group and n != 2007):
            continue
        h = pointed(e[0].text)
        matches = [x for x in group if consonants(x[0].text) == consonants(h)]
        exact = [x for x in matches if pointed(x[0].text) == h]
        selected = exact or matches or group
        tag = TAGS.get(n) or POS[selected[0].findtext('pos')]
        gloss = GLOSSES.get(n) or glosses(selected, bdb, tag)
        xlit = XLIT.get(n) or (matches and selected[0][0].get('xlit')) or e[0].get('xlit')
        if (matches and n not in XLIT and selected[0][0].get('xlit')
                and re.search(r'[\u05b0-\u05bc\u05c7]', selected[0][0].text)):
            h = pointed(selected[0][0].text).strip('־')
        elif n not in XLIT:
            xlit = e[0].get('xlit')
        assert all((code, consonants(h), gloss, xlit, tag)), code
        assert consonants(h) == consonants(e[0].text), code
        result.append([code, h, gloss, xlit.strip(), tag])
    assert len(result) == len({r[0] for r in result}) == 7991
    return sorted(result, key=lambda r: int(r[0][1:]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, help='optional local copy of the three pinned XML files')
    args = parser.parse_args()
    rows = build(args.source_dir)
    payload = '[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in rows) + '\n]\n'
    (HERE / 'entries.json').write_bytes(payload.encode('utf-8'))
    print(f'Wrote {len(rows):,} Hebrew entries')
