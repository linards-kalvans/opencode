import json
from datetime import date
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from support import server

def request(url, data=None):
    req = Request(url + '/items', data=json.dumps(data).encode() if data is not None else None, headers={'Content-Type': 'application/json'})
    try:
        response = urlopen(req, timeout=3)
    except HTTPError as exc:
        response = exc
    with response:
        return response.status, json.load(response)

def test_api_create_list():
    with server(lambda: date(2024, 2, 29)) as url:
        assert request(url, {'name': 'Synthetic pear'})[0] == 201
        assert request(url)[1] == {'items': ['Synthetic pear'], 'date': '2024-02-29'}

def test_api_reject_invalid():
    with server(lambda: date(2024, 3, 1)) as url:
        assert request(url, {'name': ''}) == (400, {'message': 'Invalid item'})
        assert request(url)[1]['items'] == []

def test_api_reject_duplicate():
    with server(lambda: date(2024, 3, 1)) as url:
        assert request(url, {'name': 'Synthetic pear'})[0] == 201
        assert request(url, {'name': 'Synthetic pear'}) == (409, {'message': 'Duplicate item'})
