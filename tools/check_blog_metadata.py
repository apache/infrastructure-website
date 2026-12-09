#!/usr/bin/env python3
# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.
"""Catch blog metadata mistakes that break or confuse the Pelican build.

1. Two posts must not produce the same blog/{slug}.html. Pelican derives
   the slug from the title unless `slug:` is set, so a copy-pasted title
   makes the whole build abort with "is to be overwritten".
2. A newsletter_MM_YY.md file must have a title month/year and a `date:`
   that both match its file name.

The whole blog directory is checked, because a collision involves two
files and only one of them may be part of the change.
"""

import pathlib
import re
import sys
import unicodedata

BLOG_DIR = pathlib.Path(__file__).resolve().parent.parent / "content" / "blog"

MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]

NEWSLETTER_FILE = re.compile(r"newsletter_(\d{2})[_-](\d{2})\.md$")
TITLE_MONTH_YEAR = re.compile(r"\b(" + "|".join(MONTHS) + r")\s+(\d{4})\b",
                              re.IGNORECASE)
DATE_YEAR_MONTH = re.compile(r"(\d{4})-(\d{2})")


def read_metadata(path):
    """Return the lower-cased `key: value` header of a Markdown post."""
    meta = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            break
        key, sep, value = line.partition(":")
        if not sep or not re.fullmatch(r"[A-Za-z_]+", key.strip()):
            break
        meta[key.strip().lower()] = value.strip().strip("'\"").strip()
    return meta


def slugify(value):
    """Pelican's default slugify (SLUG_REGEX_SUBSTITUTIONS, lower-cased)."""
    value = unicodedata.normalize("NFKD", value)
    value = value.encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^\w\s-]", "", value).strip()
    value = re.sub(r"[-\s]+", "-", value)
    return value.lower()


def main():
    errors = []
    owners = {}
    for path in sorted(BLOG_DIR.glob("*.md")):
        meta = read_metadata(path)
        name = path.relative_to(BLOG_DIR.parent.parent)
        if "title" not in meta:
            continue  # Pelican skips the file; nothing is written
        slug = meta.get("slug") or slugify(meta["title"])
        owners.setdefault(slug, []).append(name)

        match = NEWSLETTER_FILE.search(path.name)
        if not match:
            continue
        month, year = int(match.group(1)), 2000 + int(match.group(2))
        expected = f"{MONTHS[month - 1].capitalize()} {year}"
        title = TITLE_MONTH_YEAR.search(meta["title"])
        if not title or (MONTHS.index(title.group(1).lower()) + 1,
                         int(title.group(2))) != (month, year):
            errors.append(f"{name}: title {meta['title']!r} should name "
                          f"{expected}, as the file name does")
        date = DATE_YEAR_MONTH.search(meta.get("date", ""))
        if not date or (int(date.group(2)), int(date.group(1))) != (month, year):
            errors.append(f"{name}: date {meta.get('date')!r} is not in "
                          f"{expected}, as the file name is")

    for slug, files in owners.items():
        if len(files) > 1:
            listed = ", ".join(str(f) for f in files)
            errors.append(f"blog/{slug}.html would be written by {len(files)} "
                          f"posts ({listed}); change a title or set `slug:`")

    for error in errors:
        print(error, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
