# -*- coding: utf-8 -*-

import os
import subprocess
import sys
from datetime import date as date_type, datetime

import moment
import pytz

from .Config import g_conf
from .Typography import spacing_html


def _is_empty(value):
    """Return True for missing/blank frontmatter values."""
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ""
    return False


def _warn_ignored_tag(value):
    print("Warning: ignoring unsupported tag value %r" % (value,),
          file=sys.stderr)


def _normalize_tags(value):
    """Normalize tags to a list of safe non-empty string tag names.

    Falsy values (None, "", False, [], 0, {}, etc.) become []. Container
    entries (mappings and nested lists/tuples/sets) are ignored because they
    cannot be used as URL/archive directory names. Scalars are converted to
    strings, stripped, and empty results are dropped.
    """
    if not value:
        return []

    if isinstance(value, (list, tuple, set, frozenset)):
        items = list(value)
    elif isinstance(value, dict):
        items = [value]
    else:
        items = [value]

    tags = []
    for item in items:
        if item is None:
            continue
        if isinstance(item, (dict, list, tuple, set, frozenset)):
            _warn_ignored_tag(item)
            continue
        if isinstance(item, bytes):
            text = item.decode("utf-8", errors="replace")
        elif isinstance(item, (str, int, float, bool)):
            text = str(item)
        else:
            _warn_ignored_tag(item)
            continue
        text = text.strip()
        if text:
            tags.append(text)
    return tags


def _site_timezone():
    """Return the configured site timezone, falling back to UTC."""
    try:
        return pytz.timezone(g_conf.locale or "UTC")
    except Exception:
        return pytz.timezone("UTC")


def _normalize_datetime(dt):
    """Make every date timezone-aware in the site's timezone.

    Frontmatter dates are naive wall-clock values and are localized to the
    site timezone (matching the historical behavior). Git and filesystem
    timestamps carry an absolute instant and are converted to the site
    timezone. All resulting datetimes are aware and comparable with each
    other, so ``Content.cmp_by_date`` never mixes naive and aware values.
    """
    tz = _site_timezone()
    if dt.tzinfo is None:
        # pytz requires localize() rather than replace(tzinfo=...) to get the
        # correct historical offset.
        return tz.localize(dt)
    return dt.astimezone(tz)


def _parse_date_text(value):
    """Parse a frontmatter/YAML/git date value into a naive or aware datetime.

    Returns None only for an empty value. A non-empty value that cannot be
    parsed raises ValueError with the underlying failure reason.
    """
    if isinstance(value, datetime):
        return value
    if isinstance(value, date_type):
        return datetime(value.year, value.month, value.day)

    text = str(value).strip()
    if not text:
        return None
    try:
        parsed = moment.date(text).date
    except Exception as exc:
        raise ValueError(str(exc) or type(exc).__name__) from exc
    if not isinstance(parsed, datetime):
        raise ValueError('invalid or unrecognized date format')
    return parsed


def get_git_first_commit_date(path):
    """Return the ISO author date of the first commit adding ``path``.

    Uses an argument list (no shell) so paths containing CJK characters and
    spaces work on every platform. Returns None when git is unavailable, the
    file is untracked, or it has no commit history.
    """
    if not path:
        return None

    try:
        file_path = os.path.abspath(path)
        if not os.path.isfile(file_path):
            return None
        result = subprocess.run(
            [
                "git", "log",
                "--diff-filter=A", "--follow",
                "--format=%aI", "-1",
                "--", os.path.basename(file_path),
            ],
            cwd=os.path.dirname(file_path),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return None

    if result.returncode != 0:
        return None

    for line in result.stdout.splitlines():
        line = line.strip()
        if line:
            return line
    return None


def get_file_creation_date(path):
    """Return the local file's creation time, falling back to mtime.

    Windows/macOS expose st_birthtime; on filesystems that do not, use
    st_mtime as a practical fallback. Returns None if the file is unreadable.
    """
    if not path:
        return None
    try:
        stat_result = os.stat(path)
    except OSError:
        return None

    timestamp = getattr(stat_result, "st_birthtime", None)
    if timestamp is None or timestamp <= 0:
        timestamp = stat_result.st_mtime

    try:
        return datetime.fromtimestamp(timestamp, tz=pytz.UTC)
    except (OSError, OverflowError, ValueError):
        return None


class Metadata(dict):
    """Metadata

    文章以及页面的元数据
    """

    def __init__(self, fr, path=None):
        dict.__init__({})
        if not isinstance(fr, dict):
            fr = {}

        # layout: post / page, defaults to post
        layout = fr.get("layout")
        if _is_empty(layout):
            layout = "post"
        self["layout"] = str(layout).strip()

        # title: frontmatter title, otherwise the filename without extension
        raw_title = fr.get("title")
        if _is_empty(raw_title):
            if path:
                raw_title = os.path.splitext(os.path.basename(path))[0]
            else:
                raw_title = ""
        else:
            raw_title = str(raw_title)
        self["title"] = spacing_html(raw_title)

        # slug: explicit value, otherwise the raw (unformatted) title
        slug = fr.get("slug")
        if _is_empty(slug):
            slug = raw_title
        self["slug"] = str(slug)

        # date: frontmatter -> git first commit -> local file creation time
        resolved_date = None
        raw_date = fr.get("date")
        if not _is_empty(raw_date):
            try:
                parsed = _parse_date_text(raw_date)
            except ValueError as exc:
                raise ValueError(
                    "Invalid date in frontmatter of %s: %r (%s)"
                    % (path or '<string>', raw_date, exc)) from exc
            if parsed is None:
                # Defensive: _is_empty already excludes blank strings.
                raise ValueError(
                    "Invalid date in frontmatter of %s: %r "
                    "(invalid or unrecognized date format)"
                    % (path or '<string>', raw_date))
            resolved_date = _normalize_datetime(parsed)

        if resolved_date is None:
            git_date = get_git_first_commit_date(path)
            if git_date:
                try:
                    parsed = _parse_date_text(git_date)
                except ValueError:
                    parsed = None
                if parsed is not None:
                    resolved_date = _normalize_datetime(parsed)

        if resolved_date is None:
            file_date = get_file_creation_date(path)
            if file_date is not None:
                resolved_date = _normalize_datetime(file_date)

        if resolved_date is None:
            # Last-resort guard for synthetic metadata not backed by a file.
            resolved_date = _normalize_datetime(datetime.now())

        # Re-wrap the normalized aware datetime without calling
        # Moment.locale(), which is incompatible with dateparser's fixed
        # offset tzinfo objects.
        self["date"] = moment.date(resolved_date)

        status = fr.get("status")
        if _is_empty(status):
            status = "publish"
        self["status"] = str(status).strip()

        author = fr.get("author")
        if _is_empty(author):
            author = g_conf.author
        self["author"] = str(author)

        self["banner"] = str(fr.get("banner", ""))
        self["excerpt"] = spacing_html(str(fr.get("excerpt", "")))
        self["path"] = ""
        self["showfull"] = bool(fr.get("showfull", False))
        self["comment"] = bool(fr.get("comment", True))

        # 解析包含的 tag（无序），falsy 值回退为空列表，并始终规范化为 list
        self["tags"] = _normalize_tags(fr.get("tags", []))

        # 解析包含的类别（有序）
        self["categories"] = fr.get("categories", []) or []
        if len(self["categories"]) == 0:
            self["categories"].append('Default')
