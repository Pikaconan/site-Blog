# -*- coding: utf-8 -*-
"""CJK-English typography spacing (Pangu-style) for Maverick.

Pure Python standard library implementation that inserts spaces between CJK
characters and Latin letters / digits / select half-width symbols in plain text
and rendered HTML, while protecting code blocks, inline code, scripts, styles,
math formulas, URLs, emails, HTML tags/attributes, and entities.
"""

from html.parser import HTMLParser
import re

# CJK ideographs, Kana, Bopomofo, radicals (intentionally excludes CJK punctuation)
CJK = (
    r'\u2e80-\u2eff'
    r'\u2f00-\u2fdf'
    r'\u3040-\u309f'
    r'\u30a0-\u30ff'
    r'\u3100-\u312f'
    r'\u3200-\u32ff'
    r'\u3400-\u4dbf'
    r'\u4e00-\u9fff'
    r'\uf900-\ufaff'
)

# Latin letters (including accented Latin-1 letters, excluding × \u00d7 and ÷ \u00f7) & digits
ANS = r'A-Za-z0-9\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u00ff'

CJK_CHAR_RE = re.compile(rf'^[{CJK}]$')
ANS_CHAR_RE = re.compile(rf'^[{ANS}]$')

# Plain-text spacing regexes (all idempotent)
_CJK_ANS_RE = re.compile(rf'([{CJK}])([{ANS}])')
_ANS_CJK_RE = re.compile(rf'([{ANS}])([{CJK}])')
_CJK_OPEN_BRACKET_RE = re.compile(rf'([{CJK}])([(\[{{])')
_CLOSE_BRACKET_CJK_RE = re.compile(rf'([)\]}}])([{CJK}])')
_CJK_PREFIX_ANS_RE = re.compile(
    rf'([{CJK}])((?:[@#$¥€£][{ANS}]|\$[ \t]+[{ANS}]|\.[A-Za-z]))'
)
_ANS_SUFFIX_CJK_RE = re.compile(rf'([{ANS}](?:\+\+|[%+#℃℉°]))([{CJK}])')
_CJK_QUOTED_RE = re.compile(rf'([{CJK}])("[^"\n]+")')
_QUOTED_CJK_RE = re.compile(rf'("[^"\n]+")([{CJK}])')

# Protected spans in plain text
_ENTITY_RE = re.compile(r'&(?:[A-Za-z][A-Za-z0-9]+|#[0-9]+|#[xX][0-9A-Fa-f]+);')

# URL protection.  Supports ASCII and CJK hosts/paths while leaving trailing
# Chinese sentence text and punctuation outside the protected span.
_URL_ASCII = r"A-Za-z0-9\-._~:/?#\[\]@!$&'()*+,;=%"
_URL_SEP = r"/?#&=_%\-."
_CJK_TLD = (
    r'(?:中国|中國|中文|公司|网络|網絡|在线|在線|网站|網站|集团|集團|'
    r'商城|商店|网店|網店|娱乐|娛樂|游戏|遊戲|移动|移動|购物|購物|'
    r'测试|測試|我爱你|我愛你)'
)
_HOST_LABEL = rf'(?:[A-Za-z0-9]|[{CJK}])(?:[A-Za-z0-9\-]|[{CJK}])*'
_HOST = rf'(?:{_HOST_LABEL}\.)+(?:[A-Za-z]{{2,}}|{_CJK_TLD})'
_URL_PATH_PART = rf'(?:[/?#](?:[{_URL_ASCII}]|[{CJK}])*)'
_URL_RE = re.compile(
    r'(?:https?://|ftp://)' + _HOST + r'(?::\d+)?' + _URL_PATH_PART
    + r'|mailto:[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'
)
# Delimiters after which CJK text is likely part of a URL path/query.
_URL_KEEP_CJK_AFTER = set('/?#&=_-%.')
_URL_STRONG_SEP = set('/?#&=')
_URL_ASCII_SET = set(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    "-._~:/?#[]@!$&'()*+,;=%"
)
_EMAIL_RE = re.compile(
    r'(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?![A-Za-z0-9._%+-])'
)
_TRAILING_URL_PUNCT = set('.,;:!?')
_WS_ENTITY_END_RE = re.compile(r'(?:\s|&nbsp;|&#160;|&#x[aA]0;)$')
_WS_ENTITY_START_RE = re.compile(r'^(?:\s|&nbsp;|&#160;|&#x[aA]0;)')
_END_ENTITY_RE = re.compile(r'&(?:[A-Za-z][A-Za-z0-9]+|#[0-9]+|#[xX][0-9A-Fa-f]+;)$')
_START_ENTITY_RE = re.compile(r'^&(?:[A-Za-z][A-Za-z0-9]+|#[0-9]+|#[xX][0-9A-Fa-f]+);')
_START_ANS_PREFIX_RE = re.compile(rf'^(?:[{ANS}]|[(\[{{]|[@#$¥€£][{ANS}]|\$[ \t]+[{ANS}]|\.[A-Za-z])')
_END_ANS_SUFFIX_RE = re.compile(rf'(?:[{ANS}]|[)\]}}]|[{ANS}](?:\+\+|[%+#℃℉°]))$')
_CODE_START_CHARS = set(
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
    '_@#$./\\~+-([{'
)
_CODE_END_CHARS = set(
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
    '_@#$%/\\~+-)]}'
)
_PURE_URL_RE = re.compile(r'^(?:https?://|ftp://|mailto:)\S+$')

# HTML tag categories
VOID_TAGS = frozenset({
    'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
    'link', 'meta', 'param', 'source', 'track', 'wbr',
})

# Tags whose interior text MUST NOT be modified
SKIP_CONTENT_TAGS = frozenset({
    'pre', 'code', 'script', 'style', 'textarea', 'kbd', 'samp', 'var',
    'math', 'svg', 'noscript', 'rt', 'rp',
})

# Inline code-like tags: interior skipped, exterior boundary MAY get spacing
INLINE_CODE_TAGS = frozenset({'code', 'kbd', 'samp', 'var'})

# Inline phrasing tags that allow spacing across tag boundaries
INLINE_SPACING_TAGS = frozenset({
    'a', 'abbr', 'b', 'bdi', 'bdo', 'cite', 'code', 'data', 'del', 'dfn',
    'em', 'i', 'ins', 'kbd', 'mark', 'q', 's', 'samp', 'small', 'span',
    'strong', 'time', 'u', 'var',
})

# Ancestor tags inside which inline boundary spacing is completely disabled
BOUNDARY_DISABLED_TAGS = frozenset({
    'pre', 'script', 'style', 'textarea', 'math', 'svg', 'noscript',
    'ruby', 'rt', 'rp', 'sup', 'sub',
})


def _pick_sentinel(text: str) -> str:
    for code in range(0xE000, 0xE100):
        ch = chr(code)
        if ch not in text:
            return ch
    return '\x00'


def _trim_url_match(url: str) -> str:
    """Trim trailing sentence punctuation or unmatched closing brackets."""
    while url:
        last = url[-1]
        if last in _TRAILING_URL_PUNCT:
            url = url[:-1]
        elif last == ')' and url.count(')') > url.count('('):
            url = url[:-1]
        elif last == ']' and url.count(']') > url.count('['):
            url = url[:-1]
        else:
            break
    return url


def _truncate_url_cjk_suffix(raw: str) -> str:
    """Trim trailing natural Chinese text from a broad URL match.

    CJK path segments are kept when they are preceded by a URL delimiter, are
    followed (through ASCII URL characters) by a strong delimiter such as
    '/', or are directly followed by an ASCII letter.  A trailing CJK phrase
    attached after an ASCII path segment (e.g. '/docs查看第2页') is left out.
    """
    scheme_pos = raw.find('://')
    if scheme_pos == -1:
        return raw
    rest_start = scheme_pos + 3
    path_start = -1
    for idx in range(rest_start, len(raw)):
        if raw[idx] in '/?#':
            path_start = idx
            break
    if path_start == -1:
        return raw

    path = raw[path_start:]
    out = []
    i = 0
    n = len(path)
    while i < n:
        ch = path[i]
        if not CJK_CHAR_RE.match(ch):
            out.append(ch)
            i += 1
            continue
        j = i + 1
        while j < n and CJK_CHAR_RE.match(path[j]):
            j += 1
        prev = path[i - 1] if i > 0 else ''
        keep = bool(prev and prev in _URL_KEEP_CJK_AFTER)
        if not keep:
            k = j
            while k < n and path[k] in _URL_ASCII_SET:
                k += 1
            ascii_run = path[j:k]
            if any(c in _URL_STRONG_SEP for c in ascii_run):
                keep = True
            elif ascii_run and ascii_run[0].isalpha():
                keep = True
        if not keep:
            return raw[:path_start] + ''.join(out)
        out.append(path[i:j])
        i = j
    return raw[:path_start] + ''.join(out)


_AMOUNT_RE = re.compile(r'\d+(?:[.,]\d+)*')
_MATH_COMMAND_RE = re.compile(r'\\[A-Za-z]+')
_MATH_FEATURE_CHARS = set('+-*/=<>^_{}|')


def _looks_like_currency_math(content: str) -> bool:
    """Return True when ``$<content>$`` is likely two currency markers, not math."""
    m = _AMOUNT_RE.match(content)
    if not m:
        return False
    rest = content[m.end():]
    if not rest:
        return False

    # Currency amount immediately followed by natural CJK text/sentence
    # punctuation wins over math-looking symbols later in the span (e.g.
    # "$100买USB-C，公式$x...$").  The closing '$' here is actually the next
    # formula's opening delimiter, not the end of this amount.
    first = rest[0]
    if CJK_CHAR_RE.match(first):
        return True
    if first in ',;:.!?':
        return True
    if first.isspace():
        stripped = rest.lstrip()
        if not stripped:
            return True
        c = stripped[0]
        if CJK_CHAR_RE.match(c):
            return True
        if c in ',;:.!?':
            return True

    # Clear LaTeX commands or math operators mean this is a real formula even
    # if it starts with a number (e.g. "$2 x+\text{中A}$").
    if _MATH_COMMAND_RE.search(content):
        return False
    if any(ch in _MATH_FEATURE_CHARS for ch in content):
        return False

    if first.isspace():
        stripped = rest.lstrip()
        # A single trailing variable such as "$2 x$" is math, while plain
        # words / currency codes after an amount are treated as currency.
        if len(stripped) == 1 and stripped.isascii() and stripped.isalpha():
            return False
        return True
    if first.isascii() and first.isalpha():
        # "$2x$": number directly followed by a variable letter.
        return False
    return True

def _protect_math_spans(text: str, make_placeholder) -> str:
    """Find and protect display/inline math spans without mistaking currency."""
    out = []
    i = 0
    n = len(text)
    last = 0

    def emit(start, end):
        nonlocal last
        out.append(text[last:start])
        out.append(make_placeholder('O', text[start:end]))
        last = end

    while i < n:
        ch = text[i]
        if ch == '\\':
            if i + 1 < n:
                nxt = text[i + 1]
                if nxt == '(':
                    end = text.find('\\)', i + 2)
                    if end != -1:
                        emit(i, end + 2)
                        i = end + 2
                        continue
                elif nxt == '[':
                    end = text.find('\\]', i + 2)
                    if end != -1:
                        emit(i, end + 2)
                        i = end + 2
                        continue
                elif nxt == '$':
                    i += 2
                    continue
            i += 1
            continue

        if ch != '$':
            i += 1
            continue

        # Display math $$...$$
        if i + 1 < n and text[i + 1] == '$':
            j = i + 2
            close = -1
            while j + 1 < n:
                if text[j] == '\\':
                    j += 2
                    continue
                if text[j] == '$' and text[j + 1] == '$':
                    close = j
                    break
                j += 1
            if close != -1 and close > i + 2:
                emit(i, close + 2)
                i = close + 2
                continue
            i += 1
            continue

        # Inline math $...$: opening '$' not followed by whitespace/end/newline
        if i + 1 >= n or text[i + 1].isspace():
            i += 1
            continue

        k = i + 1
        close = -1
        invalid = False
        while k < n:
            c = text[k]
            if c == '\\':
                if k + 1 < n:
                    k += 2
                    continue
                invalid = True
                break
            if c == '\n':
                invalid = True
                break
            if c == '$':
                if k > i + 1 and not text[k - 1].isspace() and not (
                    k + 1 < n and text[k + 1].isdigit()
                ):
                    close = k
                else:
                    invalid = True
                break
            k += 1
        if invalid or close == -1:
            i += 1
            continue

        content = text[i + 1:close]
        if _looks_like_currency_math(content):
            i += 1
            continue

        emit(i, close + 1)
        i = close + 1

    out.append(text[last:])
    return ''.join(out)


def _apply_spacing_rules(text: str) -> str:
    text = _CJK_ANS_RE.sub(r'\1 \2', text)
    text = _ANS_CJK_RE.sub(r'\1 \2', text)
    text = _CJK_OPEN_BRACKET_RE.sub(r'\1 \2', text)
    text = _CLOSE_BRACKET_CJK_RE.sub(r'\1 \2', text)
    text = _CJK_PREFIX_ANS_RE.sub(r'\1 \2', text)
    text = _ANS_SUFFIX_CJK_RE.sub(r'\1 \2', text)
    text = _CJK_QUOTED_RE.sub(r'\1 \2', text)
    text = _QUOTED_CJK_RE.sub(r'\1 \2', text)
    return text


def spacing_text(text: str, _unescape_dollar: bool = False) -> str:
    """Insert spaces between CJK and English/numbers in plain text.

    Protects math formulas, HTML entities, URLs, and email addresses.
    Idempotent: calling multiple times produces the same result.
    """
    if not text or not isinstance(text, str):
        return text

    sentinel = _pick_sentinel(text)
    tokens = []

    def make_placeholder(kind: str, raw: str) -> str:
        idx = len(tokens)
        tokens.append(raw)
        return f'{sentinel}{kind}{idx}{sentinel}'

    def protect_url(match):
        raw = match.group(0)
        trimmed = _truncate_url_cjk_suffix(raw)
        trimmed = _trim_url_match(trimmed)
        suffix = raw[len(trimmed):]
        return make_placeholder('U', trimmed) + suffix

    def protect_email(match):
        return make_placeholder('U', match.group(0))

    # 1. Protect math formulas (opaque)
    protected = _protect_math_spans(text, make_placeholder)
    # Escaped dollar signs left outside math came from Markdown "\$" escapes.
    if _unescape_dollar:
        protected = protected.replace('\\$', '$')
    # 2. Protect HTML entities (opaque)
    protected = _ENTITY_RE.sub(lambda m: make_placeholder('O', m.group(0)), protected)
    # 3. Protect URLs and emails (interior protected, exterior can space against CJK)
    protected = _URL_RE.sub(protect_url, protected)
    protected = _EMAIL_RE.sub(protect_email, protected)

    # 4. Apply CJK-English spacing rules
    spaced = _apply_spacing_rules(protected)

    # 5. Space CJK directly adjacent to URL/email placeholders
    if tokens:
        u_pat = re.escape(sentinel) + r'U\d+' + re.escape(sentinel)
        spaced = re.sub(rf'([{CJK}])({u_pat})', r'\1 \2', spaced)
        spaced = re.sub(rf'({u_pat})([{CJK}])', r'\1 \2', spaced)

        # 6. Restore placeholders in reverse order to handle any nested replacements cleanly
        placeholder_re = re.compile(
            re.escape(sentinel) + r'[OU](\d+)' + re.escape(sentinel)
        )
        spaced = placeholder_re.sub(lambda m: tokens[int(m.group(1))], spaced)

    return spaced


# ---------------------------------------------------------------------------
# Source-preserving HTML tokenizer
# ---------------------------------------------------------------------------

_TAG_NAME_RE = re.compile(r'<([A-Za-z][A-Za-z0-9:_-]*)')
_END_TAG_NAME_RE = re.compile(r'</([A-Za-z][A-Za-z0-9:_-]*)')
_HREF_RE = re.compile(
    r"""\bhref\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""",
    re.IGNORECASE,
)


def _find_tag_end(source: str, start: int) -> int:
    """Return index just after the closing '>' of a tag, respecting quotes."""
    i = start + 1
    quote = None
    n = len(source)
    while i < n:
        ch = source[i]
        if quote:
            if ch == quote:
                quote = None
        else:
            if ch in '"\'':
                quote = ch
            elif ch == '>':
                return i + 1
        i += 1
    return -1


def _extract_href(raw_tag: str):
    m = _HREF_RE.search(raw_tag)
    if not m:
        return None
    return m.group(1) or m.group(2) or m.group(3) or ''


_RAWTEXT_TAGS = frozenset({'script', 'style', 'textarea'})


def _find_protected_end(source: str, tag: str, start: int):
    """Find the matching end tag for a protected element.

    Rawtext elements use the first closing tag.  Other protected elements
    (pre/code/svg/math/...) support nesting and skip comments and CDATA so
    end-tag lookalikes inside them cannot close the protected region early.
    """
    n = len(source)
    if tag in _RAWTEXT_TAGS:
        close_re = re.compile(r'</' + re.escape(tag) + r'\s*>', re.IGNORECASE)
        cm = close_re.search(source, start)
        if cm:
            return cm.start(), cm.end()
        return None

    depth = 1
    i = start
    while i < n:
        lt = source.find('<', i)
        if lt == -1:
            return None
        if source.startswith('<!--', lt):
            end = source.find('-->', lt + 4)
            if end == -1:
                return None
            i = end + 3
            continue
        if source[lt:lt + 9].upper() == '<![CDATA[':
            end = source.find(']]>', lt + 9)
            if end == -1:
                return None
            i = end + 3
            continue
        if source.startswith('<!', lt) or source.startswith('<?', lt):
            end = _find_tag_end(source, lt)
            if end == -1:
                return None
            i = end
            continue
        m_end = _END_TAG_NAME_RE.match(source, lt)
        if m_end:
            end = _find_tag_end(source, lt)
            if end == -1:
                return None
            if m_end.group(1).lower() == tag:
                depth -= 1
                if depth == 0:
                    return lt, end
            i = end
            continue
        m_start = _TAG_NAME_RE.match(source, lt)
        if m_start:
            end = _find_tag_end(source, lt)
            if end == -1:
                return None
            if m_start.group(1).lower() == tag:
                raw = source[lt:end]
                if not raw[:-1].rstrip().endswith('/'):
                    depth += 1
            i = end
            continue
        i = lt + 1
    return None


def _tokenize_html(source: str):
    """Tokenize HTML into a flat list of tokens whose ``raw`` concatenates to source.

    Non-text markup is kept as exact source slices.  Interiors of protected
    elements (pre/code/script/style/textarea/svg/math/...) are emitted as a
    single protected text token that is never modified.
    """
    tokens = []
    n = len(source)
    i = 0
    text_start = 0

    def add_text(raw: str, protected: bool = False):
        if not raw:
            return
        if tokens and tokens[-1]['kind'] == 'text' and not protected and not tokens[-1].get('protected'):
            tokens[-1]['raw'] += raw
        else:
            tokens.append({'kind': 'text', 'raw': raw, 'protected': protected})

    while i < n:
        lt = source.find('<', i)
        if lt == -1:
            break

        # Comments
        if source.startswith('<!--', lt):
            if lt > text_start:
                add_text(source[text_start:lt])
            end = source.find('-->', lt + 4)
            end = n if end == -1 else end + 3
            tokens.append({'kind': 'other', 'raw': source[lt:end]})
            i = end
            text_start = i
            continue

        # CDATA sections (preserve exact content, including closing ']]>')
        if source[lt:lt + 9].upper() == '<![CDATA[':
            if lt > text_start:
                add_text(source[text_start:lt])
            end = source.find(']]>', lt + 9)
            end = n if end == -1 else end + 3
            tokens.append({'kind': 'other', 'raw': source[lt:end]})
            i = end
            text_start = i
            continue

        # Declarations / processing instructions
        if source.startswith('<!', lt) or source.startswith('<?', lt):
            end = _find_tag_end(source, lt)
            if end == -1:
                # Unclosed declaration/PI: treat '<' as literal text.
                i = lt + 1
                continue
            if lt > text_start:
                add_text(source[text_start:lt])
            tokens.append({'kind': 'other', 'raw': source[lt:end]})
            i = end
            text_start = i
            continue

        # End tag
        m_end = _END_TAG_NAME_RE.match(source, lt)
        if m_end:
            end = _find_tag_end(source, lt)
            if end == -1:
                i = lt + 1
                continue
            if lt > text_start:
                add_text(source[text_start:lt])
            tag_l = m_end.group(1).lower()
            tokens.append({
                'kind': 'end',
                'tag': tag_l,
                'raw': source[lt:end],
            })
            i = end
            text_start = i
            continue

        # Start tag
        m_start = _TAG_NAME_RE.match(source, lt)
        if m_start:
            end = _find_tag_end(source, lt)
            if end == -1:
                i = lt + 1
                continue
            if lt > text_start:
                add_text(source[text_start:lt])
            raw = source[lt:end]
            tag_l = m_start.group(1).lower()
            inside = raw[:-1].rstrip()
            self_closing = inside.endswith('/')
            attrs = {'href': _extract_href(raw)} if tag_l == 'a' else {}

            if tag_l in SKIP_CONTENT_TAGS and not self_closing and tag_l not in VOID_TAGS:
                tokens.append({
                    'kind': 'start',
                    'tag': tag_l,
                    'raw': raw,
                    'attrs': attrs,
                })
                cm = _find_protected_end(source, tag_l, end)
                if cm:
                    close_start, close_end = cm
                    interior = source[end:close_start]
                    if interior:
                        tokens.append({
                            'kind': 'text',
                            'raw': interior,
                            'protected': True,
                        })
                    tokens.append({
                        'kind': 'end',
                        'tag': tag_l,
                        'raw': source[close_start:close_end],
                    })
                    i = close_end
                else:
                    interior = source[end:]
                    if interior:
                        tokens.append({
                            'kind': 'text',
                            'raw': interior,
                            'protected': True,
                        })
                    i = n
                text_start = i
                continue

            if self_closing:
                kind = 'startend'
            elif tag_l in VOID_TAGS:
                kind = 'void'
            else:
                kind = 'start'
            tokens.append({
                'kind': kind,
                'tag': tag_l,
                'raw': raw,
                'attrs': attrs,
            })
            i = end
            text_start = i
            continue

        # Literal '<' (e.g. "a < b"): keep scanning from the next character.
        i = lt + 1

    if text_start < n:
        add_text(source[text_start:])
    return tokens


class _HTMLTextExtractor(HTMLParser):
    def __init__(self):
        # Let HTMLParser decode real character references while preserving
        # bare ampersands such as "AT&T" and "a&b=2" verbatim.
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag.lower() in ('script', 'style', 'noscript'):
            self.skip_depth += 1

    def handle_endtag(self, tag):
        if tag.lower() in ('script', 'style', 'noscript') and self.skip_depth > 0:
            self.skip_depth -= 1

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_data(self, data):
        if self.skip_depth == 0:
            self.parts.append(data)

    def handle_comment(self, data):
        pass

    def handle_decl(self, decl):
        pass

    def handle_pi(self, data):
        pass

    def unknown_decl(self, data):
        pass


def html_to_text(html_text: str) -> str:
    """Extract visible plain text from rendered HTML.

    Returns plain text (HTML entities decoded), preserving bare ampersands
    and not inventing semicolons.  Callers rendering into HTML must escape it.
    """
    if not html_text or not isinstance(html_text, str):
        return html_text
    parser = _HTMLTextExtractor()
    parser.feed(html_text)
    parser.close()
    return ''.join(parser.parts)


def _pop_matching_tag(stack, tag: str):
    for i in range(len(stack) - 1, -1, -1):
        if stack[i][0] == tag:
            del stack[i:]
            return


def _needs_inline_boundary_space(
    left_text: str,
    right_text: str,
    left_is_code: bool,
    right_is_code: bool,
) -> bool:
    if not left_text or not right_text:
        return False

    # Already separated by whitespace or non-breaking space entity
    if _WS_ENTITY_END_RE.search(left_text) or _WS_ENTITY_START_RE.search(right_text):
        return False

    # Do not insert across raw HTML entities
    if _END_ENTITY_RE.search(left_text) or _START_ENTITY_RE.search(right_text):
        return False

    left_ch = left_text[-1]
    right_ch = right_text[0]
    left_is_cjk = bool(CJK_CHAR_RE.match(left_ch))
    right_is_cjk = bool(CJK_CHAR_RE.match(right_ch))

    if left_is_cjk and right_is_cjk:
        return False

    if left_is_cjk:
        if right_is_code and right_ch in _CODE_START_CHARS:
            return True
        if _START_ANS_PREFIX_RE.match(right_text):
            return True
        return False

    if right_is_cjk:
        if left_is_code and left_ch in _CODE_END_CHARS:
            return True
        if _END_ANS_SUFFIX_RE.search(left_text):
            return True
        return False

    return False


def _boundary_text(raw: str) -> str:
    """Visible text used only for boundary character checks on protected nodes."""
    return re.sub(r'<[^>]*>', '', raw)


def spacing_html(html_text: str) -> str:
    """Insert CJK-English spacing into rendered HTML safely.

    Uses source-preserving tokenization: non-text tokens, protected element
    interiors (pre/code/script/style/textarea/math/svg/...), entities and bare
    ampersands are kept verbatim.  Only unprotected text nodes and safe inline
    tag boundaries receive inserted spaces.
    """
    if not html_text or not isinstance(html_text, str):
        return html_text

    tokens = _tokenize_html(html_text)

    # Pass 1: Space interior text nodes outside SKIP_CONTENT_TAGS
    open_stack = []  # list of (tag, is_skip, href)
    for tok in tokens:
        kind = tok['kind']
        if kind == 'start':
            tag = tok['tag']
            is_skip = tag in SKIP_CONTENT_TAGS
            href = tok.get('attrs', {}).get('href') if tag == 'a' else None
            open_stack.append((tag, is_skip, href))
        elif kind == 'end':
            _pop_matching_tag(open_stack, tok['tag'])
        elif kind == 'text':
            in_skip = tok.get('protected') or any(is_skip for _, is_skip, _ in open_stack)
            in_code = any(t in INLINE_CODE_TAGS for t, _, _ in open_stack)
            tok['in_skip'] = in_skip
            tok['in_code'] = in_code
            if tok.get('protected'):
                tok['boundary_text'] = _boundary_text(tok['raw'])
            if not in_skip:
                stripped = tok['raw'].strip()
                active_href = None
                for t, _, h in reversed(open_stack):
                    if t == 'a':
                        active_href = h
                        break
                is_bare_link_text = bool(
                    active_href is not None
                    and stripped
                    and (stripped == active_href or _PURE_URL_RE.match(stripped))
                )
                if not is_bare_link_text:
                    tok['raw'] = spacing_text(tok['raw'], _unescape_dollar=True)

    # Pass 2: Space inline tag boundaries (e.g. 中文<strong>English</strong>测试)
    # Track insertions as mapping: token_index -> insert space AFTER token_index
    insert_after = set()
    open_tags = []  # list of (tag,)
    inline_depth = 0
    last_text = None  # (raw, in_code)
    gap_positions = []  # list of (after_token_idx, depth, is_inside_skip)
    gap_has_inline_tag = False

    def reset_boundary():
        nonlocal last_text, gap_positions, gap_has_inline_tag
        last_text = None
        gap_positions = []
        gap_has_inline_tag = False

    def text_for_boundary(tok):
        if tok.get('protected'):
            return tok.get('boundary_text', tok['raw'])
        return tok['raw']

    for idx, tok in enumerate(tokens):
        kind = tok['kind']
        in_disabled = any(t in BOUNDARY_DISABLED_TAGS for (t,) in open_tags)

        if kind == 'start':
            tag = tok['tag']
            open_tags.append((tag,))
            if in_disabled or tag in BOUNDARY_DISABLED_TAGS:
                reset_boundary()
            elif tag in INLINE_SPACING_TAGS:
                inline_depth += 1
                if last_text is not None:
                    gap_has_inline_tag = True
                    in_skip_now = any(t in SKIP_CONTENT_TAGS for (t,) in open_tags)
                    gap_positions.append((idx, inline_depth, in_skip_now))
            else:
                inline_depth = 0
                reset_boundary()

        elif kind == 'end':
            tag = tok['tag']
            was_disabled = in_disabled or tag in BOUNDARY_DISABLED_TAGS
            _pop_matching_tag(open_tags, tag)
            if was_disabled:
                inline_depth = sum(
                    1 for (t,) in open_tags if t in INLINE_SPACING_TAGS
                )
                reset_boundary()
            elif tag in INLINE_SPACING_TAGS:
                inline_depth = max(0, inline_depth - 1)
                if last_text is not None:
                    gap_has_inline_tag = True
                    in_skip_now = any(t in SKIP_CONTENT_TAGS for (t,) in open_tags)
                    gap_positions.append((idx, inline_depth, in_skip_now))
            else:
                inline_depth = sum(
                    1 for (t,) in open_tags if t in INLINE_SPACING_TAGS
                )
                reset_boundary()

        elif kind in ('void', 'startend', 'other'):
            reset_boundary()

        elif kind == 'text':
            if in_disabled or not tok['raw']:
                continue
            current_text = text_for_boundary(tok)
            if last_text is not None and gap_has_inline_tag and gap_positions:
                prev_raw, prev_in_code = last_text
                safe_positions = [
                    item for item in gap_positions if not item[2]
                ]
                if safe_positions and _needs_inline_boundary_space(
                    prev_raw, current_text, prev_in_code, tok.get('in_code', False)
                ):
                    # Choose the shallowest nesting level outside skip tags
                    best_idx, _, _ = min(safe_positions, key=lambda item: item[1])
                    insert_after.add(best_idx)
            last_text = (current_text, tok.get('in_code', False))
            in_skip_now = any(t in SKIP_CONTENT_TAGS for (t,) in open_tags)
            gap_positions = [(idx, inline_depth, in_skip_now)]
            gap_has_inline_tag = False

    if not insert_after:
        return ''.join(tok['raw'] for tok in tokens)

    out = []
    for idx, tok in enumerate(tokens):
        out.append(tok['raw'])
        if idx in insert_after:
            out.append(' ')
    return ''.join(out)
