"""Pure screening and normalization functions from the local audit."""
import re
from unicodedata import normalize

def require(value):
    if not value:
        raise ValueError('Snapshot consistency check failed')


def text_key(t):
    return re.sub(r'[\s，。？！、,.!?…]+', '', normalize('NFKC', t)).casefold()


def stages(d):
    first = d['primary'] != '-'
    sent = d['second'] is not None
    passed = sent and d['second'] != '-'
    screen = d['publication_screen'] is not None
    keep = d['result'] == 'keep'
    surviving = keep or d['result'] == 'duplicate_text'
    require((not screen or passed) and (not surviving or (screen and not d['masked'])))
    return dict(pool=True, masked=d['masked'], first=first,
                blocked=first and not sent, rescued=sent and not first, rescued_kept=keep and not first,
                sent=sent, passed=passed, screen=screen, cleared=surviving, keep=keep)


# Structural exclusions only. Do not use reviewer tags, category or verdict.
PASTE = re.compile(
    r'[“”「」『』"【】]|^\s*(?:>|#|[-*+] |\d+[.、)]\s|From:|转发|引用|原文|译文|'
    r'用户[:：]|助手[:：]|(?:chatgpt|assistant|user|system)\s*[:：])|'
    r'\x60\x60\x60|https?://|www\.|<\w+[^>]*>|\[.{0,15}\]\(|'
    r'\b(?:traceback|import \w+|def \w+|function \w+|BEGIN PROMPT)\b|'
    r'(?:他说|她说|对方说|原话|摘自|来源|正文|回复|内容如下|如下|粘贴|转述|转载|'
    r'翻译以下|翻译下面|帮我翻译|系统提示|聊天记录|这段话|引自)\s*[:：]|'
    r'(?:^|\n)[^\n]{1,18}[:：].*\n|\d{1,2}:\d\d[:：]\d\d|'
    r'\[文件\]|\[链接\]|\[聊天记录\]|\[图片\]|〔[^〕]+〕|'
    r'(?:\.pdf|\.docx|\.xlsx|\.py)\b|^.{1,15}说[:：]', re.I | re.M)
CJK = re.compile(r'[\u3400-\u9fff]')


def exclusion(t):
    if not CJK.search(t) or re.fullmatch(r'(\[[^\]]+\]\s*)+', t):
        return 'no_chinese'
    if len(t) > 500 or re.search(r'[\r\n]', t) or PASTE.search(t):
        return 'possible_paste'
    return ''


def check_cleaners(final, meta):
    expected = {'model':meta['model'], 'reasoning_effort':meta['effort']}
    require(all(r.get('cleaned_by') == expected for r in final.values()))
    return len(final)
