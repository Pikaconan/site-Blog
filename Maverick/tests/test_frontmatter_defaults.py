# -*- coding: utf-8 -*-
"""Tests for frontmatter defaults, date fallbacks and hidden-dir pruning."""

import functools
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime

MAVERICK_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
REPO_ROOT = os.path.dirname(MAVERICK_ROOT)
if MAVERICK_ROOT not in sys.path:
    sys.path.insert(0, MAVERICK_ROOT)


def _write(path, text, newline=''):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline=newline) as f:
        f.write(text)


class TestFrontmatterParsingAndDefaults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import moment  # noqa: F401
            import yaml  # noqa: F401
            cls.has_deps = True
        except ImportError:
            cls.has_deps = False

    def setUp(self):
        if not self.has_deps:
            self.skipTest('Maverick runtime dependencies not installed')
        from Maverick.Config import g_conf
        self._g_conf = g_conf
        self._orig_author = g_conf.author
        self._orig_locale = g_conf.locale
        g_conf.author = '原谅糖'
        g_conf.locale = 'Asia/Shanghai'

    def tearDown(self):
        if self.has_deps:
            self._g_conf.author = self._orig_author
            self._g_conf.locale = self._orig_locale

    def test_no_frontmatter_and_body_horizontal_rule(self):
        from Maverick.Content import Content
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'plain-post.md')
            _write(path, '第一段。\n\n---\n\n第二段。\n')
            c = Content(path)
            self.assertEqual(c.get_meta('title'), 'plain-post')
            self.assertEqual(c.get_meta('slug'), 'plain-post')
            self.assertEqual(c.get_meta('layout'), 'post')
            self.assertEqual(c.get_meta('status'), 'publish')
            self.assertEqual(c.get_meta('author'), '原谅糖')
            self.assertEqual(c.get_meta('tags'), [])
            self.assertIn('<hr', c.parsed)
            self.assertIn('第二段', c.parsed)
            self.assertEqual(c.text, '第一段。\n\n---\n\n第二段。\n')

    def test_empty_frontmatter_and_crlf_bom(self):
        from Maverick.Content import Content
        with tempfile.TemporaryDirectory() as tmp:
            p1 = os.path.join(tmp, 'empty.md')
            _write(p1, '---\n---\n\n正文一。\n')
            c1 = Content(p1)
            self.assertEqual(c1.text, '\n正文一。\n')
            self.assertEqual(c1.get_meta('title'), 'empty')
            self.assertEqual(c1.get_meta('layout'), 'post')

            p2 = os.path.join(tmp, 'crlf.md')
            _write(p2, '\ufeff---\r\ntitle: CRLF标题\r\nlayout: page\r\n---\r\n\r\n正文二。\r\n')
            c2 = Content(p2)
            self.assertEqual(c2.get_meta('title'), 'CRLF 标题')
            self.assertEqual(c2.get_meta('slug'), 'CRLF标题')
            self.assertEqual(c2.get_meta('layout'), 'page')
            self.assertNotIn('title:', c2.text)
            self.assertIn('正文二', c2.text)

    def test_partial_frontmatter_only_excerpt(self):
        from Maverick.Content import Content
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'Gemini现已接管本博客.md')
            _write(path, '---\nexcerpt: 吃上了Gemini，很好。\n---\n\n正文。\n')
            c = Content(path)
            self.assertEqual(c.get_meta('title'), 'Gemini 现已接管本博客')
            self.assertEqual(c.get_meta('slug'), 'Gemini现已接管本博客')
            self.assertEqual(c.excerpt, '吃上了 Gemini，很好。')
            self.assertEqual(c.get_meta('layout'), 'post')
            self.assertEqual(c.get_meta('status'), 'publish')
            self.assertEqual(c.get_meta('author'), '原谅糖')
            self.assertEqual(c.get_meta('tags'), [])

    def test_body_separator_after_real_frontmatter_not_eaten(self):
        from Maverick.Content import Content
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'sep.md')
            _write(path,
                   '---\n'
                   'title: 正文分隔线\n'
                   'date: 2020/01/02 03:04:05\n'
                   '---\n\n'
                   '上面。\n\n'
                   '---\n\n'
                   '下面。\n')
            c = Content(path)
            self.assertEqual(c.get_meta('title'), '正文分隔线')
            self.assertIn('<hr', c.parsed)
            self.assertIn('下面', c.parsed)

    def test_empty_fields_use_defaults_and_explicit_layout_page(self):
        from Maverick.Content import Content
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'Page 示例.markdown')
            _write(path,
                   '---\n'
                   'layout: page\n'
                   'title: ""\n'
                   'slug: ""\n'
                   'date: ""\n'
                   'status: ""\n'
                   'author: ""\n'
                   'tags: ""\n'
                   '---\n\n'
                   '页面正文。\n')
            c = Content(path)
            self.assertEqual(c.get_meta('layout'), 'page')
            self.assertEqual(c.get_meta('title'), 'Page 示例')
            self.assertEqual(c.get_meta('slug'), 'Page 示例')
            self.assertEqual(c.get_meta('status'), 'publish')
            self.assertEqual(c.get_meta('author'), '原谅糖')
            self.assertEqual(c.get_meta('tags'), [])
            self.assertIsNotNone(c.get_meta('date').tzinfo)

    def test_corrupted_yaml_frontmatter_raises_with_path_and_location(self):
        from Maverick.Content import Content
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'broken.md')
            _write(path,
                   '---\n'
                   'status: draft\n'
                   'title: foo: bar\n'
                   '---\n'
                   'DRAFT_BODY_QA\n')
            with self.assertRaises(ValueError) as cm:
                Content(path)
            msg = str(cm.exception)
            self.assertIn(path, msg)
            self.assertIn('Invalid frontmatter', msg)
            self.assertIn('line 3', msg)
            self.assertRegex(msg, r'column \d+')
            self.assertIn('mapping values are not allowed here', msg)

    def test_invalid_frontmatter_date_raises_with_path(self):
        from Maverick.Content import Content
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'bad-date.md')
            _write(path,
                   '---\n'
                   'status: draft\n'
                   'date: 2026-02-31\n'
                   '---\n'
                   'DRAFT_BODY_QA\n')
            with self.assertRaises(ValueError) as cm:
                Content(path)
            msg = str(cm.exception)
            self.assertIn(path, msg)
            self.assertIn('Invalid frontmatter', msg)
            self.assertIn('day is out of range for month', msg)

    def test_non_mapping_frontmatter_block_preserves_full_body(self):
        from Maverick.Content import Content
        cases = [
            ('comment.md', '---\n# 正文标题\n---\nTEST'),
            ('null.md', '---\nnull\n---\nTEST'),
            ('list.md', '---\n- a\n- b\n---\nTEST'),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in cases:
                with self.subTest(name=name):
                    path = os.path.join(tmp, name)
                    _write(path, text)
                    c = Content(path)
                    self.assertEqual(c.text, text)

    def test_non_frontmatter_shapes_are_not_treated_as_frontmatter(self):
        from Maverick.Content import Content
        cases = [
            ('single.md', '---'),
            ('blank-first.md', '\n---\nstatus: draft\n---\nbody\n'),
            ('middle.md', 'intro\n\n---\n\nmore\n'),
            ('no-open.md', '正文\n---\nstatus: draft\n'),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in cases:
                with self.subTest(name=name):
                    path = os.path.join(tmp, name)
                    _write(path, text)
                    c = Content(path)
                    self.assertEqual(c.text, text)
                    self.assertEqual(c.get_meta('status'), 'publish')

    def test_tags_falsy_and_legacy_field_semantics(self):
        import io
        from contextlib import redirect_stderr
        from Maverick.Content import Content
        from Maverick.Metadata import Metadata
        for falsy in (False, None, '', '   ', [], 0, {}):
            with self.subTest(falsy=falsy):
                self.assertEqual(Metadata({'tags': falsy})['tags'], [])
        self.assertEqual(Metadata({'tags': '单个'})['tags'], ['单个'])
        self.assertEqual(Metadata({'tags': ('a', 'b')})['tags'], ['a', 'b'])
        self.assertEqual(Metadata({'tags': 123})['tags'], ['123'])
        self.assertEqual(Metadata({'tags': ' a '})['tags'], ['a'])
        self.assertEqual(Metadata({'tags': ['  ', 'blog']})['tags'], ['blog'])
        with redirect_stderr(io.StringIO()):
            self.assertEqual(Metadata({'tags': {'name': 'blog'}})['tags'], [])
            self.assertEqual(
                Metadata({'tags': ['a', {'name': 'blog'}]})['tags'], ['a'])
            self.assertEqual(
                Metadata({'tags': ['a', ['b'], ('c',), ' d ']})['tags'],
                ['a', 'd'])

        # YAML 1.1 'no' parses as False; must be a safe empty tag list.
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'tags-no.md')
            _write(path, '---\ntags: no\n---\n正文\n')
            c = Content(path)
            self.assertEqual(c.get_meta('tags'), [])

        # Restore original Maverick semantics for non-target fields.
        self.assertEqual(Metadata({'excerpt': 0})['excerpt'], '0')
        self.assertEqual(Metadata({'categories': '单分类'})['categories'],
                         '单分类')
        self.assertEqual(Metadata({'categories': []})['categories'],
                         ['Default'])
        self.assertEqual(Metadata({'categories': None})['categories'],
                         ['Default'])


class TestDateResolution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import moment  # noqa: F401
            import yaml  # noqa: F401
            cls.has_deps = True
        except ImportError:
            cls.has_deps = False

    def setUp(self):
        if not self.has_deps:
            self.skipTest('Maverick runtime dependencies not installed')
        from Maverick.Config import g_conf
        self._g_conf = g_conf
        self._orig_author = g_conf.author
        self._orig_locale = g_conf.locale
        g_conf.author = '原谅糖'
        g_conf.locale = 'Asia/Shanghai'

    def tearDown(self):
        if self.has_deps:
            self._g_conf.author = self._orig_author
            self._g_conf.locale = self._orig_locale

    def _git_env(self, commit_date):
        env = os.environ.copy()
        env['GIT_AUTHOR_DATE'] = commit_date
        env['GIT_COMMITTER_DATE'] = commit_date
        env.setdefault('GIT_AUTHOR_NAME', 'Test User')
        env.setdefault('GIT_AUTHOR_EMAIL', 'test@example.com')
        env.setdefault('GIT_COMMITTER_NAME', 'Test User')
        env.setdefault('GIT_COMMITTER_EMAIL', 'test@example.com')
        return env

    def _run_git(self, directory, env, *args):
        return subprocess.run(
            ['git', *args], cwd=directory, env=env, check=True,
            capture_output=True, text=True, encoding='utf-8',
            errors='replace')

    def _add_commit(self, directory, filename, content_text, commit_date,
                    message='commit'):
        env = self._git_env(commit_date)
        target = os.path.join(directory, filename)
        _write(target, content_text)
        self._run_git(directory, env, 'add', '-f', '--', filename)
        self._run_git(directory, env, '-c', 'commit.gpgsign=false',
                      'commit', '-q', '-m', message)
        return target

    def _init_git_commit(self, directory, filename, content_text, commit_date):
        env = self._git_env(commit_date)
        self._run_git(directory, env, 'init', '-q')
        return self._add_commit(directory, filename, content_text,
                                commit_date, message='init')

    def test_explicit_frontmatter_date_wins(self):
        from Maverick.Content import Content
        if shutil.which('git') is None:
            self.skipTest('git not available')
        with tempfile.TemporaryDirectory() as tmp:
            path = self._init_git_commit(
                tmp, '旧文件.md',
                '---\ntitle: 手写日期\ndate: 2001/02/03 04:05:06\n---\n正文\n',
                '2021-02-03T04:05:06+08:00')
            c = Content(path)
            self.assertEqual(c.get_meta('date').format('YYYY-MM-DD'), '2001-02-03')
            self.assertEqual(c.get_meta('date').format('HH:mm:ss'), '04:05:06')

    def test_git_first_commit_date_fallback_with_cjk_filename(self):
        from Maverick.Content import Content
        if shutil.which('git') is None:
            self.skipTest('git not available')
        with tempfile.TemporaryDirectory() as tmp:
            filename = '中文 文件名.md'
            path = self._init_git_commit(
                tmp, filename,
                '---\ntitle: Git日期\n---\n正文\n',
                '2021-03-04T05:06:07+08:00')
            self._add_commit(
                tmp, filename,
                '---\ntitle: Git日期\n---\n正文更新\n',
                '2023-07-08T09:10:11+08:00', message='second commit')
            # Verify the repository really has a later commit.
            latest = self._run_git(
                tmp, self._git_env('2023-07-08T09:10:11+08:00'),
                'log', '-1', '--format=%aI').stdout.strip()
            self.assertTrue(latest.startswith('2023-07-08'))
            c = Content(path)
            self.assertEqual(c.get_meta('date').format('YYYY-MM-DD'), '2021-03-04')
            self.assertEqual(c.get_meta('date').format('HH:mm:ss'), '05:06:07')
            self.assertIsNotNone(c.get_meta('date').tzinfo)

    def test_invalid_quoted_or_string_date_raises_with_path_and_value(self):
        from Maverick.Content import Content
        cases = [
            ('quoted-date.md', 'date: "2026-02-31"\n', '2026-02-31'),
            ('slash-date.md', 'date: 2026/02/31 00:00:00\n',
             '2026/02/31 00:00:00'),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for name, date_line, raw_date in cases:
                with self.subTest(name=name):
                    path = os.path.join(tmp, name)
                    _write(path,
                           '---\n'
                           'status: draft\n'
                           + date_line +
                           '---\n'
                           'DRAFT_BODY_QA\n')
                    with self.assertRaises(ValueError) as cm:
                        Content(path)
                    msg = str(cm.exception)
                    self.assertIn(path, msg)
                    self.assertIn(raw_date, msg)
                    self.assertIn('Invalid date in frontmatter', msg)
                    self.assertRegex(msg.lower(),
                                     r'invalid|unrecognized|day is out of range')

    def test_blank_date_still_falls_back(self):
        from Maverick.Content import Content
        from Maverick.Metadata import _site_timezone
        cases = [
            ('empty-date.md', 'date: ""\n'),
            ('spaces-date.md', 'date: "   "\n'),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for name, date_line in cases:
                with self.subTest(name=name):
                    path = os.path.join(tmp, name)
                    _write(path, '---\ntitle: 空白日期\n' + date_line +
                           '---\n正文\n')
                    c = Content(path)
                    dt = c.get_meta('date').date
                    self.assertIsNotNone(dt.tzinfo)
                    now = datetime.now(tz=_site_timezone())
                    self.assertLess(abs((dt - now).total_seconds()), 300)

    def test_local_uncommitted_file_creation_time_fallback(self):
        from Maverick.Content import Content
        from Maverick.Metadata import _site_timezone
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, '未提交.md')
            _write(path, '无 frontmatter 的新文章。\n')
            c = Content(path)
            dt = c.get_meta('date').date
            self.assertIsNotNone(dt.tzinfo)
            now = datetime.now(tz=_site_timezone())
            self.assertLess(abs((dt - now).total_seconds()), 300)

    def test_file_creation_time_prefers_birthtime_then_mtime(self):
        from types import SimpleNamespace
        from unittest import mock
        import pytz
        from Maverick.Content import Content
        from Maverick.Metadata import (get_file_creation_date,
                                       _site_timezone)
        birth = datetime(2020, 1, 2, 3, 4, 5, tzinfo=pytz.UTC)
        mtime = datetime(2010, 5, 6, 7, 8, 9, tzinfo=pytz.UTC)

        with mock.patch('Maverick.Metadata.os.stat', return_value=SimpleNamespace(
                st_birthtime=birth.timestamp(),
                st_mtime=mtime.timestamp())):
            self.assertEqual(get_file_creation_date('fake.md'), birth)

        with mock.patch('Maverick.Metadata.os.stat', return_value=SimpleNamespace(
                st_mtime=mtime.timestamp())):
            self.assertEqual(get_file_creation_date('fake.md'), mtime)

        with mock.patch('Maverick.Metadata.os.stat', return_value=SimpleNamespace(
                st_birthtime=0, st_mtime=mtime.timestamp())):
            self.assertEqual(get_file_creation_date('fake.md'), mtime)

        # Metadata/Content must use the distinguished file timestamp rather
        # than now or the later mtime.
        tz = _site_timezone()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'file-time.md')
            _write(path, '无 frontmatter 的新文章。\n')
            with mock.patch('Maverick.Metadata.get_git_first_commit_date',
                            return_value=None), \
                    mock.patch('Maverick.Metadata.os.stat',
                               return_value=SimpleNamespace(
                                   st_birthtime=birth.timestamp(),
                                   st_mtime=mtime.timestamp())):
                c_birth = Content(path)
            self.assertEqual(c_birth.get_meta('date').date,
                             birth.astimezone(tz))
            with mock.patch('Maverick.Metadata.get_git_first_commit_date',
                            return_value=None), \
                    mock.patch('Maverick.Metadata.os.stat',
                               return_value=SimpleNamespace(
                                   st_mtime=mtime.timestamp())):
                c_mtime = Content(path)
            self.assertEqual(c_mtime.get_meta('date').date,
                             mtime.astimezone(tz))

    def test_cross_timezone_date_sorting_and_normalization(self):
        import pytz
        from Maverick.Content import Content
        from Maverick.Metadata import _site_timezone
        cases = [
            ('A', '2020-01-01T00:30:00+05:30',
             datetime(2019, 12, 31, 19, 0, tzinfo=pytz.UTC)),
            ('B', '2019-12-31T20:00:00-05:00',
             datetime(2020, 1, 1, 1, 0, tzinfo=pytz.UTC)),
            ('C', '2020-01-01T02:00:00Z',
             datetime(2020, 1, 1, 2, 0, tzinfo=pytz.UTC)),
        ]
        tz = _site_timezone()
        with tempfile.TemporaryDirectory() as tmp:
            items = {}
            for title, date_str, expected_utc in cases:
                path = os.path.join(tmp, title + '.md')
                _write(path,
                       '---\n'
                       'title: ' + title + '\n'
                       'date: ' + date_str + '\n'
                       '---\n正文\n')
                c = Content(path)
                self.assertIsNotNone(c.get_meta('date').date.tzinfo)
                self.assertEqual(c.get_meta('date').date,
                                 expected_utc.astimezone(tz))
                items[title] = c
            ordered = sorted(items.values(),
                             key=functools.cmp_to_key(Content.cmp_by_date),
                             reverse=True)
            self.assertEqual([i.get_meta('title') for i in ordered],
                             ['C', 'B', 'A'])

    def test_mixed_date_sources_sort_without_type_error(self):
        from Maverick.Content import Content
        if shutil.which('git') is None:
            self.skipTest('git not available')
        with tempfile.TemporaryDirectory() as tmp:
            p_explicit = os.path.join(tmp, 'explicit.md')
            _write(p_explicit,
                   '---\ntitle: 手写\ndate: 2000/01/01 00:00:00\n---\n正文\n')
            p_git = self._init_git_commit(
                tmp, 'git.md',
                '---\ntitle: Git时间\n---\n正文\n',
                '2021-03-04T05:06:07+08:00')
            p_new = os.path.join(tmp, 'new.md')
            _write(p_new, '---\ntitle: 新文件\n---\n正文\n')

            items = [Content(p_explicit), Content(p_git), Content(p_new)]
            old_article = os.path.join(
                REPO_ROOT, 'src', '记录', '2019-09-03-Markdown 基本语法.md')
            if os.path.exists(old_article):
                items.append(Content(old_article))

            items.sort(key=functools.cmp_to_key(Content.cmp_by_date),
                       reverse=True)
            # Pairwise comparison must not raise TypeError for all items.
            for i in range(len(items) - 1):
                self.assertLessEqual(
                    Content.cmp_by_date(items[i + 1], items[i]), 0)
            self.assertEqual(items[0].get_meta('title'), '新文件')
            titles = [i.get_meta('title') for i in items]
            self.assertIn('Git 时间', titles)
            self.assertIn('手写', titles)
            # New uncommitted file > 2021 git commit > old 2019 article > 2000
            self.assertLess(titles.index('Git 时间'), titles.index('手写'))
            if os.path.exists(old_article):
                self.assertLess(titles.index('Git 时间'),
                                titles.index('Markdown 基本语法'))
                self.assertLess(titles.index('Markdown 基本语法'),
                                titles.index('手写'))


class TestHiddenDirectoryPruning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import moment  # noqa: F401
            import yaml  # noqa: F401
            import mistune  # noqa: F401
            cls.has_deps = True
        except ImportError:
            cls.has_deps = False

    def setUp(self):
        if not self.has_deps:
            self.skipTest('Maverick runtime dependencies not installed')
        from Maverick.Config import g_conf
        self._g_conf = g_conf
        self._orig_author = g_conf.author
        self._orig_locale = g_conf.locale
        g_conf.author = '原谅糖'
        g_conf.locale = 'Asia/Shanghai'

    def tearDown(self):
        if self.has_deps:
            self._g_conf.author = self._orig_author
            self._g_conf.locale = self._orig_locale

    def test_builder_prunes_source_hidden_directory(self):
        from Maverick.Builder import Builder
        from types import SimpleNamespace

        recorded = {}

        class StubTemplate:
            def render(self, conf, posts, pages):
                recorded['posts'] = list(posts)
                recorded['pages'] = list(pages)

        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, 'src')
            dist = os.path.join(tmp, 'dist')
            _write(os.path.join(src, '公开文章.md'),
                   '---\ntitle: 公开文章\ndate: 2020/01/01 00:00:00\n---\n正文\n')
            _write(os.path.join(src, '记录', '普通文章.md'),
                   '---\ntitle: 普通文章\ndate: 2020/01/02 00:00:00\n---\n正文\n')
            _write(os.path.join(src, '记录', 'hidden', 'nested.md'),
                   '---\ntitle: 嵌套Hidden\ndate: 2020/01/05 00:00:00\n---\n正文\n')
            _write(os.path.join(src, 'hidden', '秘密文章.md'),
                   '---\ntitle: 秘密文章\ndate: 2020/01/03 00:00:00\n---\n正文\n')
            # A corrupt hidden file would raise if the pruned directory were
            # scanned at all.
            _write(os.path.join(src, 'hidden', '损坏文章.md'),
                   '---\nstatus: draft\ntitle: foo: bar\n---\nDRAFT_BODY_QA\n')
            _write(os.path.join(src, 'about.md'),
                   '---\nlayout: page\ntitle: 关于\nslug: about\ndate: 2020/01/04 00:00:00\n---\n关于\n')

            conf = SimpleNamespace(
                source_dir=src + os.sep,
                build_dir=dist,
                category_by_folder=True,
            )
            builder = Builder(conf)
            builder.setup_theme = lambda: setattr(
                builder, '_template', StubTemplate())

            from unittest import mock
            from Maverick.Utils import safe_read as real_safe_read
            called = []

            def spy_safe_read(file_path):
                called.append(file_path)
                return real_safe_read(file_path)

            with mock.patch('Maverick.Content.safe_read', new=spy_safe_read):
                builder.build_all()

            called_paths = [
                os.path.normcase(os.path.abspath(path))
                for path in called
            ]
            self.assertTrue(called_paths)
            hidden_prefix = os.path.normcase(
                os.path.abspath(os.path.join(src, 'hidden'))) + os.sep
            for called in called_paths:
                self.assertFalse(called.startswith(hidden_prefix),
                                 'root hidden file was read: ' + called)

            post_titles = [p.get_meta('title') for p in recorded['posts']]
            page_titles = [p.get_meta('title') for p in recorded['pages']]
            self.assertIn('公开文章', post_titles)
            self.assertIn('普通文章', post_titles)
            self.assertIn('嵌套 Hidden', post_titles)
            self.assertNotIn('秘密文章', post_titles)
            self.assertNotIn('损坏文章', post_titles)
            self.assertNotIn('秘密文章', page_titles)
            self.assertEqual(page_titles, ['关于'])


class TestGalileoTagIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import moment  # noqa: F401
            import yaml  # noqa: F401
            import mistune  # noqa: F401
            import jinja2  # noqa: F401
            import feedgen  # noqa: F401
            cls.has_deps = True
        except ImportError:
            cls.has_deps = False

    def setUp(self):
        if not self.has_deps:
            self.skipTest('Maverick runtime dependencies not installed')
        from Maverick.Config import g_conf
        self._g_conf = g_conf
        self._orig_author = g_conf.author
        self._orig_locale = g_conf.locale
        self._orig_language = g_conf.language
        self._orig_site_prefix = g_conf.site_prefix
        g_conf.author = '原谅糖'
        g_conf.locale = 'Asia/Shanghai'
        g_conf.language = 'zh-CN'
        g_conf.site_prefix = 'https://yltang.cn/'

    def tearDown(self):
        if self.has_deps:
            self._g_conf.author = self._orig_author
            self._g_conf.locale = self._orig_locale
            self._g_conf.language = self._orig_language
            self._g_conf.site_prefix = self._orig_site_prefix

    def test_real_galileo_render_ignores_blank_and_container_tags(self):
        import io
        from contextlib import redirect_stderr
        from Maverick.Content import Content, ContentList
        from Maverick.Config import Config

        if REPO_ROOT not in sys.path:
            sys.path.insert(0, REPO_ROOT)
        from Galileo import Galileo

        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, 'src')
            build = os.path.join(tmp, 'dist') + os.sep
            entries = [
                ('tag-blank.md', 'tags: "   "'),
                ('tag-list.md', 'tags: ["  ", "blog"]'),
                ('tag-dict.md', 'tags: {name: blog}'),
                ('tag-mixed.md', 'tags: ["a", {"name": "blog"}]'),
            ]
            posts = ContentList()
            with redirect_stderr(io.StringIO()):
                for filename, tags_line in entries:
                    path = os.path.join(src, filename)
                    _write(path,
                           '---\n'
                           'title: ' + filename[:-3] + '\n'
                           'date: 2020/01/01 00:00:00\n'
                           + tags_line + '\n'
                           '---\n正文\n')
                    posts.append(Content(path))

            conf = Config()
            conf.site_prefix = 'https://yltang.cn/'
            conf.build_dir = build
            conf.source_dir = src + os.sep
            conf.locale = 'Asia/Shanghai'
            conf.author = '原谅糖'
            conf.language = 'zh-CN'
            conf.site_name = '测试站点'
            conf.description = '测试描述'
            conf.site_build_date = '2019-09-03T17:44+08:00'
            conf.site_logo = ''
            conf.email = ''
            conf.author_homepage = ''
            conf.key_words = []
            conf.external_links = []
            conf.nav = []
            conf.social_links = []
            conf.valine = {'enable': False}
            conf.head_addon = ''
            conf.footer_addon = ''
            conf.body_addon = ''
            conf.background_img = ''
            conf.index_page_size = 10
            conf.archives_page_size = 20
            conf.category_by_folder = False
            conf.enable_jsdelivr = {'enabled': False, 'repo': ''}

            with redirect_stderr(io.StringIO()):
                galileo = Galileo(conf, posts, ContentList())
                galileo.render()

            tag_root = os.path.join(tmp, 'dist', 'tag')
            self.assertTrue(os.path.isdir(tag_root))
            self.assertEqual(sorted(os.listdir(tag_root)), ['a', 'blog'])
            self.assertTrue(os.path.isfile(
                os.path.join(tag_root, 'a', 'index.html')))
            self.assertTrue(os.path.isfile(
                os.path.join(tag_root, 'blog', 'index.html')))


if __name__ == '__main__':
    unittest.main()
