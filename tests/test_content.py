from __future__ import annotations

import unittest

from quercus_tool.content import parse_html


class ContentTests(unittest.TestCase):
    def test_html_becomes_text_and_safe_deduplicated_links(self):
        body, links = parse_html(
            '<h1>Hello</h1><p>See <a href="/courses/1">course</a> and '
            '<a href="/courses/1">again</a>.</p><script>secret()</script>'
        )
        self.assertIn("Hello", body)
        self.assertIn("See course and again.", body)
        self.assertNotIn("secret", body)
        self.assertEqual(links, [{"url": "https://q.utoronto.ca/courses/1", "text": "course"}])

    def test_one_malformed_href_does_not_discard_other_links_or_restore_html(self):
        body, links = parse_html(
            '<a href="/courses/5/pages/a">First</a> '
            '<a href="https://[invalid">Broken</a> '
            '<a href="/courses/5/pages/b">Last</a><script>ignore()</script>'
        )
        self.assertEqual(body, "First Broken Last")
        self.assertEqual([link["text"] for link in links], ["First", "Last"])

    def test_inline_equations_and_image_only_links_keep_their_text_alternatives(self):
        body, links = parse_html(
            '<p>Find <img class="equation_image" alt="x &lt; 2" src="/equation_images/1">.</p>'
            '<a href="/courses/5/pages/labs"><img src="/files/1" alt="Lab schedule"></a>'
            '<img alt="" src="/files/2"><script>ignore()</script>'
        )
        self.assertEqual(body, "Find x < 2.\nLab schedule")
        self.assertEqual(links, [{"url": "https://q.utoronto.ca/courses/5/pages/labs", "text": "Lab schedule"}])

    def test_unsafe_schemes_are_not_extracted(self):
        _, links = parse_html('<a href="javascript:alert(1)">bad</a><a href="mailto:x@y">mail</a>')
        self.assertEqual(links, [])


if __name__ == "__main__":
    unittest.main()
