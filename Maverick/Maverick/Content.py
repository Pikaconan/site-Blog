# -*- coding: utf-8 -*-

from .Metadata import Metadata
from .Markdown import Markdown
from .Typography import spacing_html, html_to_text
from .Utils import safe_read
from .Config import g_conf

import re
import yaml


_FRONTMATTER_RE = re.compile(
    r'\A---[ \t]*\r?\n(.*?)^---[ \t]*(?:(?:\r?\n)|\Z)',
    re.DOTALL | re.MULTILINE,
)


def _frontmatter_error_message(path, exc):
    location = path if path else '<string>'
    mark = getattr(exc, 'problem_mark', None)
    if mark is not None:
        # The YAML payload starts on line 2 of the file (after opening ---).
        line = mark.line + 2
        column = mark.column + 1
        problem = getattr(exc, 'problem', None) or str(exc)
        return ('Invalid frontmatter in %s (line %d, column %d): %s'
                % (location, line, column, problem))
    return 'Invalid frontmatter in %s: %s' % (location, exc)


def parse_frontmatter(content, path=None):
    """Split a Markdown document into (frontmatter dict, body).

    Only a block that starts at the very beginning of the file is treated as
    frontmatter (after an optional UTF-8 BOM). Both LF and CRLF line endings
    are supported. A missing block, a single ``---`` line, or a non-mapping
    block leaves the whole document as body, so horizontal rules in the
    article body can never be mistaken for frontmatter.

    A block that starts with ``---`` and closes with ``---`` must contain
    either blank content or a valid YAML mapping. YAML syntax errors and
    invalid scalar values (for example an impossible date) raise ValueError
    with the file path and location instead of silently publishing the body.
    """
    if content.startswith('\ufeff'):
        content = content[1:]

    m = _FRONTMATTER_RE.match(content)
    if not m:
        return {}, content

    raw = m.group(1)
    if raw.strip() == '':
        return {}, content[m.end():]

    try:
        loaded = yaml.safe_load(raw)
    except (yaml.YAMLError, ValueError) as exc:
        raise ValueError(_frontmatter_error_message(path, exc)) from exc

    # A non-empty block that is not a YAML mapping (including comment-only or
    # "null" payloads that safe_load returns as None) is not frontmatter:
    # preserve the entire document as body so no content is swallowed.
    if not isinstance(loaded, dict):
        return {}, content

    return loaded, content[m.end():]


def group_by_tagname(tag):
    def criteria(content):
        return tag in content.get_meta('tags')
    return criteria


def group_by_category(category):
    def criteria(content):
        # direct category
        return category == content.get_meta('categories')[-1]
    return criteria


class Content():
    def __init__(self, path):
        content = safe_read(path)

        # parse frontmatter (only at the very beginning of the file)
        frontmatter, body = parse_frontmatter(content, path=path)

        self.meta = Metadata(frontmatter, path=path)
        self.meta['path'] = path
        self.text = body

        self.skip = not self.get_meta('status').lower() in [
            "publish", "published"]

        self._parsed = None
        self._excerpt = None

    def _has_explicit_excerpt(self):
        output = self.get_meta("excerpt")
        return output != "" and output != "None"

    @property
    def excerpt(self):
        if self._excerpt is None:
            output = self.get_meta("excerpt")
            if self._has_explicit_excerpt():
                self._excerpt = spacing_html(output)
                return self._excerpt

            # find <!--more-->
            index = self.parsed.find('<!--more-->')
            if index != -1:
                output = html_to_text(self.parsed[:index])
            else:
                output = html_to_text(self.parsed)
                newline_index = output.find('\n')
                if newline_index != -1:
                    output = output[:newline_index]
            self._excerpt = output

        return self._excerpt

    @property
    def excerpt_is_html(self):
        """True when the excerpt comes from explicit frontmatter HTML."""
        return self._has_explicit_excerpt()

    @property
    def excerpt_text(self):
        """Plain-text excerpt for SEO/meta contexts."""
        if self._has_explicit_excerpt():
            return html_to_text(self.excerpt)
        return self.excerpt

    @property
    def title_text(self):
        """Plain-text title for HTML text/attribute contexts."""
        return html_to_text(self.get_meta('title') or '')

    @property
    def parsed(self):
        if self._parsed is None:
            self._parsed = Markdown(self)
        return self._parsed

    def get_meta(self, key, default=None):
        return self.meta.get(key, default)

    def update_meta(self, key, value):
        self.meta[key] = value

    @staticmethod
    def cmp_by_date(content_1, content_2):
        date_1 = content_1.get_meta('date')
        date_2 = content_2.get_meta('date')
        if date_1 < date_2:
            return -1
        elif date_1 > date_2:
            return 1
        else:
            return 0


class ContentList(list):
    """Content List.

    Convinient for sorting and slicing.
    """

    def __init__(self, from_obj=[]):
        list.__init__(self, from_obj)

    def re_group(self, _func):
        """subset items with _func(item) = True
        """
        resultList = ContentList()
        for meta in self:
            if _func(meta) == True:
                resultList.append(meta)
        return resultList
