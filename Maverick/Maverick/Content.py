# -*- coding: utf-8 -*-

from .Metadata import Metadata
from .Markdown import Markdown
from .Typography import spacing_html, html_to_text
from .Utils import safe_read
from .Config import g_conf

import re
import yaml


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

        # parse frontmatter
        r = re.compile(r'---([\s\S]*?)---')
        m = r.match(content)

        self.meta = Metadata(yaml.safe_load(m.group(1)))
        self.meta['path'] = path
        self.text = content[len(m.group(0)):]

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
