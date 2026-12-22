import unittest

from quercus_tool.canvas import Quercus
from quercus_tool.cli import parser
from quercus_tool.client import CanvasClient
from quercus_tool.errors import NetworkError


class Client:
    def __init__(self):
        self.paths = []

    def get_json(self, path, **kwargs):
        self.paths.append(path)
        if path == '/api/v1/courses/42':
            assert kwargs['params'] == [('include[]', 'syllabus_body')]
            return {'id': 42, 'syllabus_body': '<a href="/courses/42/pages/labs">Labs</a>'}
        if path.endswith('/front_page'):
            return {'body': '<a href="/courses/42/pages/guide">Guide</a>'}
        slug = path.rsplit('/', 1)[1]
        return {'url': slug, 'title': slug, 'body': '''
            <a href="/courses/42/pages/labs">duplicate</a>
            <a href="/courses/42/pages/policy">policy</a>
            <a href="/courses/42/quizzes/123">quiz</a>
            <a href="/courses/42/assignments/123">assignment</a>
            <a href="https://evil.test/courses/42/pages/evil">external</a>
            <a href="/courses/43/pages/other">other course</a>
            <a href="/courses/42/pages/%2Fbad">encoded slash</a>
        '''}

    def collect(self, path, **kwargs):
        return [{'items': [{'type': 'Page', 'page_url': 'module-guide'}]}]


class GuideTests(unittest.TestCase):
    def test_guide_finds_syllabus_only_policy_and_is_bounded_same_course(self):
        client = Client()
        result = Quercus(client).guide(42)
        assert [p['url'] for p in result['pages']] == ['labs', 'guide', 'module-guide', 'policy']
        assert result['discovery']['linkedTraversalExhausted']
        assert not result['discovery']['complete']
        assert len(client.paths) == 6
        assert not any('/quizzes/' in p or '/assignments/' in p or 'evil' in p for p in client.paths)

    def test_guide_reports_unvisited_not_false_complete(self):
        result = Quercus(Client()).guide(42, limit=1)
        assert len(result['pages']) == 1
        assert result['discovery']['unvisitedPages']
        assert not result['discovery']['linkedTraversalExhausted']

    def test_guide_propagates_network_failure(self):
        class Broken(Client):
            def get_json(self, path, **kwargs):
                raise NetworkError('unavailable')
        with self.assertRaises(NetworkError):
            Quercus(Broken()).guide(42)

    def test_front_page_readonly_allowlist_and_parser(self):
        assert CanvasClient.validate_api_url('/api/v1/courses/42/front_page').endswith('/front_page')
        with self.assertRaises(NetworkError):
            CanvasClient.validate_api_url('/api/v1/courses/42/quizzes/123')
        assert parser().parse_args(['guide', '42', '--json']).limit == 24
