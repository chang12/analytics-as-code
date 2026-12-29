import json
import re
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import google.auth
import pytest
import requests
import uvicorn
from google.auth.credentials import AnonymousCredentials
from google.auth.transport.requests import AuthorizedSession

ROOT = Path(__file__).parent
DATES = {'date_s': '2023-04-29', 'date_e': '2023-04-30'}


def field(name, type_, mode='NULLABLE', **kwargs):
    return {'name': name, 'type': type_, 'mode': mode, **kwargs}


def record(*values):
    return {'f': [{'v': value} for value in values]}


class FakeBigQuery:
    """BigQuery 의 REST api 대신, 어느 request 에나 끝난 job 과 그 결과를 함께 답한다."""

    def __init__(self):
        self.sql = None
        self.fields = []
        self.rows = []

    def request(self, method, url, data=None, **kwargs):
        if method == 'POST':
            self.sql = json.loads(data)['configuration']['query']['query']
        table = {'projectId': 'p', 'datasetId': 'd', 'tableId': 't'}
        response = requests.Response()
        response.status_code = 200
        response.headers['content-type'] = 'application/json'
        response._content = json.dumps({
            'jobReference': {'projectId': 'p', 'jobId': 'j', 'location': 'US'},
            'configuration': {'jobType': 'QUERY', 'query': {'query': self.sql, 'destinationTable': table}},
            'status': {'state': 'DONE'},
            'statistics': {'query': {'statementType': 'SELECT'}},
            'jobComplete': True,
            'schema': {'fields': self.fields},
            'totalRows': str(len(self.rows)),
            'rows': self.rows,
        }).encode()
        return response


@pytest.fixture(scope='module')
def bigquery():
    return FakeBigQuery()


@pytest.fixture(scope='module')
def url(bigquery):
    config = SimpleNamespace(PROJECT_ID='p', DATASET_ID='d', PATH_TO_KEYFILE_JSON='', BASE_PATH=str(ROOT))
    with pytest.MonkeyPatch.context() as patch:
        patch.chdir(ROOT)
        patch.setenv('GOOGLE_APPLICATION_CREDENTIALS', '')
        patch.setitem(sys.modules, 'config', config)
        patch.setattr(google.auth, 'default', lambda *args, **kwargs: (AnonymousCredentials(), 'p'))
        patch.setattr(AuthorizedSession, 'request', lambda session, *args, **kwargs: bigquery.request(*args, **kwargs))

        from app import app

        server = uvicorn.Server(uvicorn.Config(app, port=0))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        deadline = time.monotonic() + 10
        while not server.started:
            assert thread.is_alive() and time.monotonic() < deadline, 'app 이 uvicorn 으로 뜨지 않는다'
            time.sleep(0.05)
        yield f'http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}'
        server.should_exit = True
        thread.join(10)


def test_index_lists_every_funnel_with_its_steps(url):
    response = requests.get(f'{url}/', timeout=10)

    assert response.status_code == 200, '첫 page 가 열리지 않는다'
    funnels = re.findall(r'<a href="(.+?)">(.+?)</a>', response.text)
    assert funnels == [
        ('funnel?name=membership', '멤버십 구독 (membership)'),
        ('funnel?name=onboarding', '온보딩 (onboarding)'),
    ], '첫 page 에서 funnel 로 갈 수 없다'
    steps = re.findall(r'<li>(.+?)</li>', response.text)
    assert steps == [
        'view_paywall', 'start_trial', 'pay_membership', 'first_open', 'sign_up', 'tutorial_completed',
    ], '첫 page 에 funnel 의 step 이 빠지거나 순서가 다르다'


def test_funnel_page_gives_the_chart_its_funnel(url):
    response = requests.get(f'{url}/funnel', params={'name': 'onboarding'}, timeout=10)

    assert response.status_code == 200, 'funnel page 가 열리지 않는다'
    funnel = re.search(r"JSON\.parse\('(.+)'\)", response.text)
    assert funnel and json.loads(funnel[1]) == {
        'name': 'onboarding',
        'human_readable_name': '온보딩',
        'steps': ['first_open', 'sign_up', 'tutorial_completed'],
    }, 'funnel page 의 chart 가 render 할 funnel 이 다르다'


def test_line_chart_page_opens(url):
    response = requests.get(f'{url}/funnel-line-chart', timeout=10)

    assert response.status_code == 200, 'line chart page 가 열리지 않는다'
    assert '/GetDataForLineChart' in response.text, 'line chart page 가 값을 가져오는 api 를 부르지 않는다'


@pytest.mark.parametrize('entity', ['user_id', 'session_id'])
def test_column_chart_api_counts_the_chosen_entity_at_each_step(url, bigquery, entity):
    bigquery.fields = [
        field('name', 'STRING'),
        *(field(name, 'INTEGER') for name in ['value', 'value_prev', 'value_init', 'idx']),
    ]
    bigquery.rows = [record('first_open', '10', None, '10', '1'), record('sign_up', '4', '10', '10', '2')]

    body = {'funnel_name': 'onboarding', 'entity': entity, **DATES}
    response = requests.post(f'{url}/GetDataForColumnChart', json=body, timeout=10)

    assert response.status_code == 200, 'column chart 의 값을 가져오지 못한다'
    assert response.json() == [
        {'name': 'first_open', 'value': 10, 'value_prev': None, 'value_init': 10, 'idx': 1},
        {'name': 'sign_up', 'value': 4, 'value_prev': 10, 'value_init': 10, 'idx': 2},
    ], 'column chart 의 값이 BigQuery 의 결과와 다르다'
    selected = re.findall(r'^select (.+?), .+ from (.+) where _date between (.+)$', bigquery.sql, re.MULTILINE)
    assert selected == [
        (entity, f'd.{step}', "'2023-04-29' and '2023-04-30'")
        for step in ['first_open', 'sign_up', 'tutorial_completed']
    ], '고른 entity, step, 기간이 아닌 것을 센다'


def test_line_chart_api_returns_the_conversion_rates_by_date(url, bigquery):
    bigquery.fields = [
        field('event_name1', 'STRING'),
        field('event_name2', 'STRING'),
        field('data', 'RECORD', 'REPEATED', fields=[field('date', 'DATE'), field('value', 'FLOAT')]),
    ]
    bigquery.rows = [
        record('a', 'b', [{'v': record('2023-04-29', '0.5')}, {'v': record('2023-04-30', '0.25')}]),
        record('b', 'c', []),
    ]

    params = {'event_names': ['a', 'b', 'c'], **DATES}
    response = requests.get(f'{url}/GetDataForLineChart', params=params, timeout=10)

    assert response.status_code == 200, 'line chart 의 값을 가져오지 못한다'
    assert response.json() == [
        {
            'event_name1': 'a',
            'event_name2': 'b',
            'data': [{'date': '2023-04-29', 'value': 0.5}, {'date': '2023-04-30', 'value': 0.25}],
        },
        {'event_name1': 'b', 'event_name2': 'c', 'data': []},
    ], 'line chart 의 값이 BigQuery 의 결과와 다르다'
    pairs = re.findall(r"'(.+)' as event_name1,\s+'(.+)' as event_name2", bigquery.sql)
    assert pairs == [('a', 'b'), ('b', 'c')], '이어진 event 의 쌍이 아닌 것의 전환율을 구한다'
    assert bigquery.sql.count("between '2023-04-29' and '2023-04-30'") == 2, '고른 기간이 아닌 전환율을 구한다'


def test_apis_reject_an_unknown_entity_and_missing_events(url):
    body = {'funnel_name': 'onboarding', 'entity': 'bad', **DATES}
    column = requests.post(f'{url}/GetDataForColumnChart', json=body, timeout=10)
    line = requests.get(f'{url}/GetDataForLineChart', params=DATES, timeout=10)

    assert column.status_code == 422, '없는 entity 로 만든 sql 을 BigQuery 에 보낸다'
    assert line.status_code == 422, 'event 없이 만든 sql 을 BigQuery 에 보낸다'
