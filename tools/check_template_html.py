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
"""Catch unclosed and unopened HTML tags in the theme templates.

Pelican copies template HTML through as is, so a missing </a> does not fail
the build; the browser silently carries the link over into the text below.

Every template must balance on its own, including the ones that are only
included by others. Jinja tags are ignored, so an element must not be opened
in one {% if %} branch and closed in another. End tags that HTML lets you
omit, such as </p> and </li>, are required too.
"""

import pathlib
import re
import sys
from html.parser import HTMLParser

JINJA = re.compile(r"{#.*?#}|{%.*?%}|{{.*?}}", re.DOTALL)

VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input",
             "link", "meta", "source", "track", "wbr"}


class TagBalance(HTMLParser):
    """Collect (line, message) for each tag without a partner."""

    def __init__(self):
        super().__init__()
        self.open_tags = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID_TAGS:
            self.open_tags.append((tag, self.getpos()[0]))

    def handle_startendtag(self, tag, attrs):
        # HTML ignores the slash: <div/> opens a div
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag not in (name for name, _ in self.open_tags):
            self.errors.append((self.getpos()[0], f"</{tag}> has no opening <{tag}>"))
            return
        while True:
            name, line = self.open_tags.pop()
            if name == tag:
                return
            self.unclosed(name, line)

    def unclosed(self, tag, line):
        self.errors.append((line, f"<{tag}> is not closed"))

    def finish(self):
        self.close()
        for tag, line in self.open_tags:
            self.unclosed(tag, line)
        return sorted(self.errors)


def check(text):
    # Keep the newlines, so that line numbers still match the file
    html = JINJA.sub(lambda match: "\n" * match.group().count("\n"), text)
    parser = TagBalance()
    parser.feed(html)
    return parser.finish()


def main(paths):
    failed = False
    for path in paths:
        for line, message in check(pathlib.Path(path).read_text(encoding="utf-8")):
            print(f"{path}:{line}: {message}", file=sys.stderr)
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
