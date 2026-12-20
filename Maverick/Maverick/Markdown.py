# -*- coding: utf-8 -*-
"""Tweaked Mistune
"""

import os
import re
from .Cache import cache_img
import mistune
from mistune.inline_parser import InlineParser
from mistune.plugins import plugin_strikethrough, plugin_footnotes, plugin_table, plugin_url
from .mistune_plugins import plugin_ruby, plugin_autotag, plugin_linkcard, plugin_inlinefootnote
from .mistune_plugins import plugin_mathblock
from .mistune_plugins import MyRenderer
from .Typography import spacing_html


class ParserHook(dict):
    """Save hook as key-value pairW
    """

    def add_hook(self, hook: str, callback: callable):
        self[hook] = callback

    def remove_hook(self, hook: str):
        if hook in self.keys():
            self.pop(hook)


g_hooks = ParserHook()


class MaverickInlineParser(InlineParser):
    r"""Keep escaped dollars intact for typography/math processing.

    Mistune normally turns ``\$`` into a literal ``$`` before Typography sees
    the rendered HTML.  Keeping ``\$`` during inline parsing allows math
    formulas such as ``$x+\$中文y$`` to remain valid; spacing_html removes the
    backslash only outside math spans.
    """
    def parse_escape(self, m, state):
        text = m.group(0)[1:]
        if text == '$':
            return 'text', '\\$'
        return 'text', text


def Markdown(content):
    renderer = MyRenderer(
        escape=False, md_path=content.get_meta("path"), g_hooks=g_hooks)
    inline = MaverickInlineParser(renderer)
    markdown = mistune.Markdown(renderer, inline=inline, plugins=[
        plugin_table, plugin_footnotes, plugin_strikethrough, plugin_url,
        plugin_autotag, plugin_mathblock,
        plugin_linkcard, plugin_ruby, plugin_inlinefootnote
    ])
    return spacing_html(markdown(content.text))
