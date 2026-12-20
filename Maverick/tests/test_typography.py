# -*- coding: utf-8 -*-
"""Unit and integration tests for CJK-English typography spacing."""

import os
import sys
import tempfile
import unittest

MAVERICK_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if MAVERICK_ROOT not in sys.path:
    sys.path.insert(0, MAVERICK_ROOT)

from Maverick.Typography import spacing_html, spacing_text


class TestSpacingText(unittest.TestCase):
    def test_cjk_english_and_numbers(self):
        cases = [
            ('Gemini现已接管本博客', 'Gemini 现已接管本博客'),
            ('折腾半天也是吃上了Gemini，目前感觉非常好。',
             '折腾半天也是吃上了 Gemini，目前感觉非常好。'),
            ('2.5G网口能匹配上NAS的2.5G网口了',
             '2.5G 网口能匹配上 NAS 的 2.5G 网口了'),
            ('距 1970年1月1日00:00:00 GMT',
             '距 1970 年 1 月 1 日 00:00:00 GMT'),
            ('MacBook Pro 14寸', 'MacBook Pro 14 寸'),
            ('S5换到S8', 'S5 换到 S8'),
            ('13mini就躺床上睡前用', '13mini 就躺床上睡前用'),
            ('哆啦A梦', '哆啦 A 梦'),
            ('全民K歌', '全民 K 歌'),
            ('熊猫小A', '熊猫小 A'),
            ('完成100%任务', '完成 100% 任务'),
            ('学习C++语言和C#开发', '学习 C++ 语言和 C# 开发'),
            ('使用@Autowired注入和#Python标签',
             '使用 @Autowired 注入和 #Python 标签'),
            ('支持.NET框架', '支持 .NET 框架'),
            ('价格$100和$200元', '价格 $100 和 $200 元'),
            ('温度30℃左右', '温度 30℃ 左右'),
            ('中文(English)测试', '中文 (English) 测试'),
            ('调用equals()方法', '调用 equals() 方法'),
            ('他说"Hello World"然后走了', '他说 "Hello World" 然后走了'),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(spacing_text(raw), expected)

    def test_fullwidth_punctuation_untouched(self):
        cases = [
            '不用语雀了，迁移至此。',
            '「Gemini」很好用',
            '使用（Test）测试',
            '更新：15.0 依旧异常耗电。',
            '他说“Hello”然后走了',
            '好.',
            '...我常用这几个指令。',
            '底层是数组+链表',
        ]
        for raw in cases:
            with self.subTest(raw=raw):
                self.assertEqual(spacing_text(raw), raw)

    def test_idempotency_and_existing_spaces(self):
        samples = [
            'Codex 救了我啊',
            'Gemini现已接管本博客',
            '访问https://yltang.cn/docs查看第2页',
            '联系pikaconan@qq.com即可',
            '这是   已有多个空格   的Test文本',
            '公式$a+b=c$和$$x^2+y^2=z^2$$测试',
        ]
        for s in samples:
            once = spacing_text(s)
            twice = spacing_text(once)
            self.assertEqual(once, twice)
        self.assertEqual(spacing_text('Codex 救了我啊'), 'Codex 救了我啊')
        self.assertEqual(spacing_text('已有  两个空格  Test'), '已有  两个空格  Test')

    def test_math_protection(self):
        cases = [
            ('公式$a+b=c$测试', '公式$a+b=c$测试'),
            ('公式 $a+b=c$ 测试', '公式 $a+b=c$ 测试'),
            ('行内$\\text{中文}a=1$公式', '行内$\\text{中文}a=1$公式'),
            ('块级$$\\text{速度}v=\\frac{s}{t}$$公式',
             '块级$$\\text{速度}v=\\frac{s}{t}$$公式'),
            ('括号\\(x_1+\\text{中文}y\\)公式', '括号\\(x_1+\\text{中文}y\\)公式'),
            ('方括号\\[a+b=\\text{测试}1\\]公式', '方括号\\[a+b=\\text{测试}1\\]公式'),
            ('实体$$a &lt; \\text{中文}b$$公式', '实体$$a &lt; \\text{中文}b$$公式'),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(spacing_text(raw), expected)

    def test_url_and_email_protection(self):
        cases = [
            ('https://example.com/中文123/test',
             'https://example.com/中文123/test'),
            ('https://example.com/search?q=中文123&lang=zh',
             'https://example.com/search?q=中文123&lang=zh'),
            ('访问https://yltang.cn查看', '访问 https://yltang.cn 查看'),
            ('访问https://yltang.cn/docs查看第2页',
             '访问 https://yltang.cn/docs 查看第 2 页'),
            ('访问https://yltang.cn。', '访问 https://yltang.cn。'),
            ('(https://yltang.cn)中文', '(https://yltang.cn) 中文'),
            ('联系pikaconan@qq.com即可', '联系 pikaconan@qq.com 即可'),
            ('联系pikaconan@qq.com。', '联系 pikaconan@qq.com。'),
            ('pikaconan@qq.com', 'pikaconan@qq.com'),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(spacing_text(raw), expected)
    def test_html_to_text_bare_ampersands_and_entities(self):
        from Maverick.Typography import html_to_text
        cases = [
            ('<pre>AT&T and a&b=2</pre>', 'AT&T and a&b=2'),
            ('<p>https://a.com/?a=1&b=2</p>', 'https://a.com/?a=1&b=2'),
            ('<p>前文&lt;b&gt;中A&lt;/b&gt;和&quot;引号&quot;。</p>',
             '前文<b>中A</b>和"引号"。'),
            ('<p>A &amp; B &amp;amp; C</p>', 'A & B &amp; C'),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(html_to_text(raw), expected)


    def test_empty_and_none(self):
        self.assertEqual(spacing_text(''), '')
        self.assertIsNone(spacing_text(None))


class TestSpacingHtml(unittest.TestCase):
    def test_basic_blocks_and_blockquote(self):
        html = (
            '<h1>Markdown基本语法</h1>'
            '<p>最近用中转的ChatGPT有点难用。</p>'
            '<blockquote><p>引用了Gemini和GPT4的内容。</p></blockquote>'
            '<ul><li>2.5G网口</li><li>60Hz屏幕</li></ul>'
            '<table><tr><td>1个字节</td><td>int类型</td></tr></table>'
        )
        expected = (
            '<h1>Markdown 基本语法</h1>'
            '<p>最近用中转的 ChatGPT 有点难用。</p>'
            '<blockquote><p>引用了 Gemini 和 GPT4 的内容。</p></blockquote>'
            '<ul><li>2.5G 网口</li><li>60Hz 屏幕</li></ul>'
            '<table><tr><td>1 个字节</td><td>int 类型</td></tr></table>'
        )
        self.assertEqual(spacing_html(html), expected)
        self.assertEqual(spacing_html(expected), expected)

    def test_skip_code_pre_script_style(self):
        cases = [
            '<pre><code>System.out.println("中文English123");</code></pre>',
            '<div class="highlight"><pre><span></span><span class="c1">//中文English</span></pre></div>',
            '<script>var title = "Gemini现已接管本博客";</script>',
            '<style>.test::after { content: "中文Test"; }</style>',
            '<code><span>中文</span><span>English</span></code>',
            '<p>使用<code>中文English</code>测试</p>',
        ]
        expected = [
            '<pre><code>System.out.println("中文English123");</code></pre>',
            '<div class="highlight"><pre><span></span><span class="c1">//中文English</span></pre></div>',
            '<script>var title = "Gemini现已接管本博客";</script>',
            '<style>.test::after { content: "中文Test"; }</style>',
            '<code><span>中文</span><span>English</span></code>',
            '<p>使用<code>中文English</code> 测试</p>',
        ]
        for raw, exp in zip(cases, expected):
            with self.subTest(raw=raw):
                self.assertEqual(spacing_html(raw), exp)

    def test_inline_tag_boundaries(self):
        cases = [
            ('<p>这是<strong>English</strong>测试</p>',
             '<p>这是 <strong>English</strong> 测试</p>'),
            ('<p>这是<strong><em>English</em></strong>测试</p>',
             '<p>这是 <strong><em>English</em></strong> 测试</p>'),
            ('<p>使用<a href="https://github.com/">GitHub</a>托管</p>',
             '<p>使用 <a href="https://github.com/">GitHub</a> 托管</p>'),
            ('<p>使用<a href="https://github.com/">GitHub</a>。</p>',
             '<p>使用 <a href="https://github.com/">GitHub</a>。</p>'),
            ('<p>运行<code>python build.py</code>命令</p>',
             '<p>运行 <code>python build.py</code> 命令</p>'),
            ('<p>调用<code>getValue()</code>方法</p>',
             '<p>调用 <code>getValue()</code> 方法</p>'),
            ('<p>使用<code>@Autowired</code>注解</p>',
             '<p>使用 <code>@Autowired</code> 注解</p>'),
            ('<p>使用<code>.java</code>文件</p>',
             '<p>使用 <code>.java</code> 文件</p>'),
            ('<p>点击<a href="https://example.com"><code>npm install</code></a>安装</p>',
             '<p>点击 <a href="https://example.com"><code>npm install</code></a> 安装</p>'),
            ('<p><strong>中文</strong><em>English</em></p>',
             '<p><strong>中文</strong> <em>English</em></p>'),
            ('<p>这是<strong>重要</strong>内容</p>',
             '<p>这是<strong>重要</strong>内容</p>'),
            ('<p>使用（<code>foo</code>）测试</p>',
             '<p>使用（<code>foo</code>）测试</p>'),
            ('<p>使用「<strong>GitHub</strong>」托管</p>',
             '<p>使用「<strong>GitHub</strong>」托管</p>'),
            ('<p>这是 <strong>English</strong> 测试</p>',
             '<p>这是 <strong>English</strong> 测试</p>'),
            ('<p><strong>un</strong>known</p>',
             '<p><strong>un</strong>known</p>'),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                out = spacing_html(raw)
                self.assertEqual(out, expected)
                # Idempotent
                self.assertEqual(spacing_html(out), expected)

    def test_footnotes_ruby_comments_attributes_preserved(self):
        cases = [
            ('<p>正文内容<sup class="footnote-ref" id="fnref-1"><a href="#fn-1">1</a></sup>继续</p>',
             '<p>正文内容<sup class="footnote-ref" id="fnref-1"><a href="#fn-1">1</a></sup>继续</p>'),
            ('<p>碳<sub>14</sub>测年</p>',
             '<p>碳<sub>14</sub>测年</p>'),
            ('<p>使用<ruby>漢字<rp>(</rp><rt>かんじ</rt><rp>)</rp></ruby>注音</p>',
             '<p>使用<ruby>漢字<rp>(</rp><rt>かんじ</rt><rp>)</rp></ruby>注音</p>'),
            ('<p>第一段Gemini内容</p><!--more--><p>第二段ChatGPT内容</p>',
             '<p>第一段 Gemini 内容</p><!--more--><p>第二段 ChatGPT 内容</p>'),
            ('<a href="https://example.com/中文123" title="中文Test">https://example.com/中文123</a>',
             '<a href="https://example.com/中文123" title="中文Test">https://example.com/中文123</a>'),
            ('<figure><img loading="lazy" src="/assets/中文1.png" alt="图片Test" /><figcaption>图片Test</figcaption></figure>',
             '<figure><img loading="lazy" src="/assets/中文1.png" alt="图片Test" /><figcaption>图片 Test</figcaption></figure>'),
            ('<meting-js server="netease" type="playlist" id="5103568179" list-max-height="329px">',
             '<meting-js server="netease" type="playlist" id="5103568179" list-max-height="329px">'),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(spacing_html(raw), expected)

    def test_unclosed_markup_nested_svg_and_comment_in_pre(self):
        cases = [
            ('中文A<!未完成', '中文 A<!未完成'),
            ('中文A<?未完成', '中文 A<?未完成'),
            ('<svg><svg>中A</svg><text>中A</text></svg>',
             '<svg><svg>中A</svg><text>中A</text></svg>'),
            ('<pre><!--</pre>-->中A</pre>',
             '<pre><!--</pre>-->中A</pre>'),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                out = spacing_html(raw)
                self.assertEqual(out, expected)
                self.assertEqual(spacing_html(out), expected)


    def test_source_preserving_protected_html_and_bare_ampersands(self):
        cases = [
            ('<pre>AT&T and a&b=2</pre>',
             '<pre>AT&T and a&b=2</pre>'),
            ('<p>https://a.com/?a=1&b=2</p>',
             '<p>https://a.com/?a=1&b=2</p>'),
            ('<svg><linearGradient></linearGradient><![CDATA[中A]]></svg>',
             '<svg><linearGradient></linearGradient><![CDATA[中A]]></svg>'),
            ('<svg><linearGradient></linearGradient><![CDATA[中A]]></svg><p>后续中文Test</p>',
             '<svg><linearGradient></linearGradient><![CDATA[中A]]></svg><p>后续中文 Test</p>'),
            ('<textarea>中文Test & a&b=2</textarea>',
             '<textarea>中文Test & a&b=2</textarea>'),
            ('<math><mi>中文</mi><mo>x</mo></math>',
             '<math><mi>中文</mi><mo>x</mo></math>'),
            ('<p>中文<code>foo中文Bar</code>中文</p>',
             '<p>中文 <code>foo中文Bar</code> 中文</p>'),
            ('<p>中<sub>2</sub>英文</p>',
             '<p>中<sub>2</sub>英文</p>'),
            ('<div>https://example.com/v2中文/abc</div>',
             '<div>https://example.com/v2中文/abc</div>'),
            ('<p>a &lt; b &amp; c 中文Test</p>',
             '<p>a &lt; b &amp; c 中文 Test</p>'),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                out = spacing_html(raw)
                self.assertEqual(out, expected)
                self.assertEqual(spacing_html(out), expected)
    def test_currency_math_with_product_names(self):
        cases = [
            ('价格$100买USB-C，公式$x中文y$结束',
             '价格 $100 买 USB-C，公式$x中文y$结束'),
            ('价格$100买C++书，公式$x+\\text{中A}$结束',
             '价格 $100 买 C++ 书，公式$x+\\text{中A}$结束'),
            ('$1+1=2$', '$1+1=2$'),
            ('$2x$', '$2x$'),
            ('公式$2 x+\\text{中A}$结束',
             '公式$2 x+\\text{中A}$结束'),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                out = spacing_text(raw)
                self.assertEqual(out, expected)
                self.assertEqual(spacing_text(out), expected)

    def test_currency_and_math_boundary_regressions(self):
        cases = [
            ('金额$100, 公式$x中文y$结束',
             '金额 $100, 公式$x中文y$结束'),
            ('金额$100; 公式$x中文y$结束',
             '金额 $100; 公式$x中文y$结束'),
            ('公式$2 x+\\text{中A}$结束',
             '公式$2 x+\\text{中A}$结束'),
            ('$x+\\$中文y$', '$x+\\$中文y$'),
            ('$2 x$', '$2 x$'),
            ('$1+1=2$', '$1+1=2$'),
            ('使用$100买A，剩下$ 20',
             '使用 $100 买 A，剩下 $ 20'),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                out = spacing_text(raw)
                self.assertEqual(out, expected)
                self.assertEqual(spacing_text(out), expected)

    def test_url_mixed_chinese_path_segment(self):
        cases = [
            ('访问https://example.com/a中文b/abc查看详情',
             '访问 https://example.com/a中文b/abc 查看详情'),
            ('访问https://example.com/a中文b/abc。',
             '访问 https://example.com/a中文b/abc。'),
            ('访问https://example.com/a中文b查看',
             '访问 https://example.com/a中文b 查看'),
            ('访问https://yltang.cn/docs查看第2页',
             '访问 https://yltang.cn/docs 查看第 2 页'),
            ('https://中文.example.com/路径',
             'https://中文.example.com/路径'),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                out = spacing_text(raw)
                self.assertEqual(out, expected)
                self.assertEqual(spacing_text(out), expected)


    def test_frontmatter_html_fields_and_pure_less_than(self):
        cases = [
            ('<a href="/中文API">看API</a>',
             '<a href="/中文API">看 API</a>'),
            ('<a href="/中文API">看API</a>标题',
             '<a href="/中文API">看 API</a> 标题'),
            ('a < b 中文', 'a < b 中文'),
            ('纯文本标题Gemini', '纯文本标题 Gemini'),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(spacing_html(raw), expected)
                self.assertEqual(spacing_html(expected), expected)


class TestMaverickIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import moment  # noqa: F401
            import mistune  # noqa: F401
            import yaml  # noqa: F401
            cls.has_deps = True
        except ImportError:
            cls.has_deps = False

    def setUp(self):
        if not self.has_deps:
            self.skipTest('Maverick runtime dependencies not installed in this Python env')

    def test_metadata_title_and_slug_isolation(self):
        from Maverick.Config import Config
        from Maverick.Metadata import Metadata
        from Maverick.Router import Router

        # 1. Default slug derived from raw title MUST NOT gain spaces
        meta_no_slug = Metadata({
            'title': 'Gemini现已接管本博客',
            'date': '2026/12/05 23:11:49',
            'excerpt': '吃上了Gemini，很不错。',
        })
        self.assertEqual(meta_no_slug['title'], 'Gemini 现已接管本博客')
        self.assertEqual(meta_no_slug['slug'], 'Gemini现已接管本博客')
        self.assertEqual(meta_no_slug['excerpt'], '吃上了 Gemini，很不错。')

        conf = Config()
        conf.site_prefix = 'https://yltang.cn/'
        router = Router(conf)
        permalink, local_path = router.gen_by_meta(meta_no_slug)
        self.assertIn('Gemini%E7%8E%B0%E5%B7%B2%E6%8E%A5%E7%AE%A1%E6%9C%AC%E5%8D%9A%E5%AE%A2/', permalink)
        self.assertTrue(local_path.endswith('archives/Gemini现已接管本博客/'))

        # 2. Explicit slug stays untouched
        meta_with_slug = Metadata({
            'title': 'Gemini现已接管本博客',
            'slug': 'gemini-takeover',
            'date': '2026/12/05 23:11:49',
        })
        self.assertEqual(meta_with_slug['title'], 'Gemini 现已接管本博客')
        self.assertEqual(meta_with_slug['slug'], 'gemini-takeover')

    def test_content_excerpts_and_body_rendering(self):
        from Maverick.Content import Content

        with tempfile.TemporaryDirectory() as tmpdir:
            # Post with explicit frontmatter excerpt + blockquote + code + math
            p1 = os.path.join(tmpdir, 'post1.md')
            with open(p1, 'w', encoding='utf-8') as f:
                f.write(
                    '---\n'
                    'layout: post\n'
                    'title: 使用Gemini写Python笔记\n'
                    'date: 2026/12/05 23:11:49\n'
                    'status: publish\n'
                    'excerpt: 折腾半天吃上了Gemini，感觉很好。\n'
                    '---\n\n'
                    '> 引用一段关于ChatGPT和Gemini的评价。\n\n'
                    '## 第1章Markdown语法\n\n'
                    '这是**English**和`code_block`以及[GitHub](https://github.com/)测试[^脚注Gemini说明]。\n\n'
                    '行内公式$a+b=\\text{中文}1$测试。\n\n'
                    '$$\n'
                    'E = mc^2 + \\text{能量}1\n'
                    '$$\n\n'
                    '| 字段 | 说明 |\n'
                    '| --- | --- |\n'
                    '| int类型 | 4个字节 |\n\n'
                    '```python\n'
                    'msg = "中文English"\n'
                    '```\n'
                )
            c1 = Content(p1)
            self.assertEqual(c1.get_meta('title'), '使用 Gemini 写 Python 笔记')
            self.assertEqual(c1.get_meta('slug'), '使用Gemini写Python笔记')
            self.assertEqual(c1.excerpt, '折腾半天吃上了 Gemini，感觉很好。')
            self.assertIn('<blockquote>\n<p>引用一段关于 ChatGPT 和 Gemini 的评价。</p></blockquote>', c1.parsed)
            self.assertIn('<h2>第 1 章 Markdown 语法</h2>', c1.parsed)
            self.assertIn(
                '这是 <strong>English</strong> 和 <code>code_block</code> 以及 <a href="https://github.com/">GitHub</a> 测试<sup class="footnote-ref"',
                c1.parsed,
            )
            self.assertIn('脚注 Gemini 说明', c1.parsed)
            self.assertIn('行内公式$a+b=\\text{中文}1$测试。', c1.parsed)
            self.assertIn('$$', c1.parsed)
            self.assertIn('E = mc^2 + \\text{能量}1', c1.parsed)
            self.assertIn('<td>int 类型</td>', c1.parsed)
            self.assertIn('<td>4 个字节</td>', c1.parsed)
            self.assertIn('中文English', c1.parsed)

            # Post with <!--more--> auto-excerpt (no frontmatter excerpt)
            p2 = os.path.join(tmpdir, 'post2.md')
            with open(p2, 'w', encoding='utf-8') as f:
                f.write(
                    '---\n'
                    'layout: post\n'
                    'title: 自动摘要Test\n'
                    'date: 2026/12/05 23:11:49\n'
                    'status: publish\n'
                    '---\n\n'
                    '第一段介绍Maverick框架和**Galileo**主题。\n'
                    '<!--more-->\n'
                    '第二段正文。\n'
                )
            c2 = Content(p2)
            self.assertEqual(c2.excerpt.strip(), '第一段介绍 Maverick 框架和 Galileo 主题。')

            # Post without frontmatter excerpt and without <!--more--> (single paragraph)
            p3 = os.path.join(tmpdir, 'post3.md')
            with open(p3, 'w', encoding='utf-8') as f:
                f.write(
                    '---\n'
                    'layout: post\n'
                    'title: 单段摘要Test\n'
                    'date: 2026/12/05 23:11:49\n'
                    'status: publish\n'
                    '---\n\n'
                    '这是一段用Gemini写的测试文字。\n'
                )
            c3 = Content(p3)
            self.assertEqual(c3.excerpt, '这是一段用 Gemini 写的测试文字。')


    def test_currency_and_inline_math_mixed(self):
        cases = [
            ('今天$100买Mac，公式$x中文y$结束',
             '今天 $100 买 Mac，公式$x中文y$结束'),
            ('使用$100买A，剩下$ 20',
             '使用 $100 买 A，剩下 $ 20'),
            ('金额$12.5元', '金额 $12.5 元'),
            ('$1+1=2$', '$1+1=2$'),
            ('公式$2x$和价格$2元', '公式$2x$和价格 $2 元'),
            ('公式 $x + 1$ 与金额 $100', '公式 $x + 1$ 与金额 $100'),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                out = spacing_text(raw)
                self.assertEqual(out, expected)
                self.assertEqual(spacing_text(out), expected)

    def test_url_with_chinese_path_domain_and_following_text(self):
        cases = [
            ('https://example.com/v2中文/abc',
             'https://example.com/v2中文/abc'),
            ('访问https://example.com/v2中文/abc查看',
             '访问 https://example.com/v2中文/abc 查看'),
            ('访问https://example.com/v2中文/abc。',
             '访问 https://example.com/v2中文/abc。'),
            ('https://中文.example.com/路径',
             'https://中文.example.com/路径'),
            ('https://例子.中国/abc',
             'https://例子.中国/abc'),
            ('访问https://中文.example.com/路径。',
             '访问 https://中文.example.com/路径。'),
            ('访问https://yltang.cn/docs查看第2页',
             '访问 https://yltang.cn/docs 查看第 2 页'),
            ('访问https://example.com，继续阅读',
             '访问 https://example.com，继续阅读'),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                out = spacing_text(raw)
                self.assertEqual(out, expected)
                self.assertEqual(spacing_text(out), expected)


    def test_auto_excerpt_preserves_code_sub_and_entities(self):
        from Maverick.Content import Content

        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, 'post_auto.md')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(
                    '---\n'
                    'layout: post\n'
                    'title: 自动摘要保护测试\n'
                    'date: 2026/12/05 23:11:49\n'
                    'status: publish\n'
                    '---\n\n'
                    '中文`foo中文Bar`中文和中<sub>2</sub>英文以及&amp;实体。\n'
                    '<!--more-->\n'
                    '正文后续内容。\n'
                )
            c = Content(path)
            self.assertIn('<code>foo中文Bar</code>', c.parsed)
            self.assertIn('中<sub>2</sub>英文', c.parsed)
            self.assertEqual(c.excerpt.strip(),
                             '中文 foo中文Bar 中文和中2英文以及&实体。')

            # Single paragraph without <!--more--> and no trailing newline issue
            path2 = os.path.join(tmpdir, 'post_auto2.md')
            with open(path2, 'w', encoding='utf-8') as f:
                f.write(
                    '---\n'
                    'layout: post\n'
                    'title: 单段自动摘要保护\n'
                    'date: 2026/12/05 23:11:49\n'
                    'status: publish\n'
                    '---\n\n'
                    '行内`中文Code`和<sub>2</sub>结尾\n'
                )
            c2 = Content(path2)
            self.assertEqual(c2.excerpt.strip(), '行内中文Code 和2结尾')

    def test_content_explicit_excerpt_and_raw_html_preservation(self):
        from Maverick.Content import Content

        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, 'post_html.md')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(
                    '---\n'
                    'layout: post\n'
                    'title: \'<a href="/中文API">看API</a>标题\'\n'
                    'date: 2026/12/05 23:11:49\n'
                    'status: publish\n'
                    'excerpt: \'<a href="/中文API">看API</a>和Gemini\'\n'
                    '---\n\n'
                    '<pre>AT&T and a&b=2</pre>\n\n'
                    '<p>https://a.com/?a=1&b=2</p>\n\n'
                    '<svg><linearGradient></linearGradient><![CDATA[中A]]></svg>\n'
                )
            c = Content(path)
            self.assertIn('href="/中文API"', c.get_meta('title'))
            self.assertIn('看 API', c.get_meta('title'))
            self.assertNotIn('/中文 API', c.get_meta('title'))
            self.assertIn('href="/中文API"', c.excerpt)
            self.assertIn('看 API', c.excerpt)
            self.assertNotIn('/中文 API', c.excerpt)
            self.assertIn('<pre>AT&T and a&b=2</pre>', c.parsed)
            self.assertIn('<p>https://a.com/?a=1&b=2</p>', c.parsed)
            self.assertIn(
                '<svg><linearGradient></linearGradient><![CDATA[中A]]></svg>',
                c.parsed,
            )


    def test_markdown_escaped_dollar_and_math_pipeline(self):
        from Maverick.Content import Content

        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, 'math.md')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(
                    '---\n'
                    'layout: post\n'
                    'title: 公式测试\n'
                    'date: 2026/12/05 23:11:49\n'
                    'status: publish\n'
                    '---\n\n'
                    '$x+\\$中文y$\n\n'
                    '公式$x+\\$中文y$结束\n\n'
                    '价格\\$100元\n\n'
                    '金额$100, 公式$x中文y$结束\n\n'
                    '公式$2 x+\\text{中A}$结束\n\n'
                    '价格$100买USB-C，公式$x中文y$结束\n\n'
                    '价格$100买C++书，公式$x+\\text{中A}$结束\n'
                )
            c = Content(path)
            self.assertIn('$x+\\$中文y$', c.parsed)
            self.assertIn('公式$x+\\$中文y$结束', c.parsed)
            self.assertIn('价格 $100 元', c.parsed)
            self.assertIn('金额 $100, 公式$x中文y$结束', c.parsed)
            self.assertIn('公式$2 x+\\text{中A}$结束', c.parsed)
            self.assertNotIn('中文 y$', c.parsed)
            self.assertNotIn('中 A}', c.parsed)
            self.assertIn('价格 $100 买 USB-C，公式$x中文y$结束', c.parsed)
            self.assertIn('价格 $100 买 C++ 书，公式$x+\\text{中A}$结束', c.parsed)
            self.assertNotIn('$x 中文 y$', c.parsed)

    def test_auto_excerpt_bare_ampersands_and_template_escaping(self):
        from Maverick.Content import Content

        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, 'amp.md')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(
                    '---\n'
                    'layout: post\n'
                    'title: 摘要符号测试\n'
                    'date: 2026/12/05 23:11:49\n'
                    'status: publish\n'
                    '---\n\n'
                    '<pre>AT&T and a&b=2</pre>\n\n'
                    '<p>https://a.com/?a=1&b=2</p>\n\n'
                    '<!--more-->\n\n'
                    '后续正文。\n'
                )
            c = Content(path)
            self.assertIn('AT&T and a&b=2', c.excerpt)
            self.assertIn('https://a.com/?a=1&b=2', c.excerpt)
            self.assertNotIn('AT&T;', c.excerpt)
            self.assertNotIn('&b;', c.excerpt)

            index_html, post_html = self._render_galileo(c)
            self.assertIn('AT&amp;T and a&amp;b=2', post_html)
            self.assertIn('AT&amp;T and a&amp;b=2', index_html)
            self.assertNotIn('AT&amp;T;', post_html)
            self.assertNotIn('&amp;b;=2', post_html)
            self.assertNotIn('AT&amp;T;', index_html)
            self.assertNotIn('&amp;b;=2', index_html)
            self.assertNotIn('&amp;amp;', post_html)
            self.assertNotIn('&amp;amp;', index_html)

    def test_escaped_html_body_excerpt_escaping_and_quotes(self):
        from Maverick.Content import Content

        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, 'escaped.md')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(
                    '---\n'
                    'layout: post\n'
                    'title: 转义正文测试\n'
                    'date: 2026/12/05 23:11:49\n'
                    'status: publish\n'
                    '---\n\n'
                    '前文&lt;b&gt;中A&lt;/b&gt;和&quot;引号&quot;。\n'
                )
            c = Content(path)
            self.assertEqual(c.excerpt, '前文<b>中 A</b>和"引号"。')
            index_html, post_html = self._render_galileo(c)
            # Auto excerpt must be displayed as literal text, not markup, and
            # must not break the meta content attribute.
            self.assertIn('前文&lt;b&gt;中 A&lt;/b&gt;和', index_html)
            self.assertNotIn('<blockquote>前文<b>', index_html)
            self.assertIn('前文&lt;b&gt;中 A&lt;/b&gt;和', post_html)
            self.assertNotIn('content="前文<b>', post_html)
            self.assertNotIn('<b>中 A</b>', index_html)
            self.assertIn('&#34;引号&#34;', post_html)
            self.assertNotIn('&amp;amp;', post_html)
            self.assertNotIn('&amp;amp;', index_html)

    def test_explicit_html_frontmatter_title_and_excerpt_in_templates(self):
        from Maverick.Content import Content

        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, 'explicit_html.md')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(
                    '---\n'
                    'layout: post\n'
                    'title: \'<a href="/中文API">看API</a>标题\'\n'
                    'date: 2026/12/05 23:11:49\n'
                    'status: publish\n'
                    'excerpt: \'<a href="/中文API">看API</a>和Gemini\'\n'
                    '---\n\n'
                    '正文内容。\n'
                )
            c = Content(path)
            self.assertIn('href="/中文API"', c.get_meta('title'))
            self.assertIn('href="/中文API"', c.excerpt)
            self.assertEqual(c.title_text, '看 API 标题')
            self.assertEqual(c.excerpt_text, '看 API 和 Gemini')
            index_html, post_html = self._render_galileo(c)
            self.assertIn('<title>看 API 标题 - 原谅糖</title>', post_html)
            self.assertIn('<meta name="description" content="看 API 和 Gemini" />',
                          post_html)
            self.assertIn('<meta property="og:description" content="看 API 和 Gemini" />',
                          post_html)
            self.assertNotIn('content="<a href=', post_html)
            self.assertNotIn('/中文 API', post_html)
            # Explicit HTML excerpt in the homepage card stays valid markup
            self.assertIn('<a href="/中文API">看 API</a>', index_html)
            self.assertIn('<h1>看 API 标题</h1>', index_html)

    def _render_galileo(self, content):
        from jinja2 import Environment, FileSystemLoader
        import json
        from types import SimpleNamespace

        template_dir = os.path.abspath(
            os.path.join(os.path.dirname(__file__), '..', '..', 'Galileo', 'templates'))

        class RouterStub:
            def gen_static_file_prefix(self):
                return 'https://yltang.cn/'
            def gen_permalink_by_content(self, c):
                return 'https://yltang.cn/archives/test/'
            def gen_permalink(self, *args):
                return 'https://yltang.cn/category/Default/'

        class MomentStub:
            def now(self):
                return self
            def format(self, fmt):
                return '2026'

        cfg = SimpleNamespace(
            language='zh-CN',
            key_words=['Maverick'],
            site_name='原谅糖',
            site_prefix='https://yltang.cn/',
            description='清醒的人最荒唐',
            background_img='',
            head_addon='',
            footer_addon='',
            body_addon='',
            author='原谅糖',
            nav=[],
            social_links=[],
            external_links=[],
            site_build_date='2019-09-03T17:44+08:00',
            site_logo='logo.png',
            valine={'enable': False},
        )
        env = Environment(loader=FileSystemLoader(template_dir))
        env.globals.update(
            config=cfg,
            Router=RouterStub(),
            fp=lambda s: str(s),
            tr=lambda s: s,
            len=len,
            moment=MomentStub(),
            json=json,
            build_navs=lambda x: '',
            build_links=lambda x: '',
            get_path=lambda x: x,
            maverick_version='test',
            search_cache_hash='hash',
        )
        post_html = env.get_template('post.html').render(
            content=content, content_prev=None, content_next=None)
        index_html = env.get_template('index.html').render(
            content_list=[content], current_page=1, max_pages=1)
        return index_html, post_html


if __name__ == '__main__':
    unittest.main()
