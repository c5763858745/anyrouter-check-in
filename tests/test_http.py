from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from unittest.mock import patch

import httpx
import pytest

from utils.http import request_with_retry, retry_delay


@pytest.mark.parametrize('status', [408, 425, 429, 500, 502, 503, 504])
def test_temporary_http_failure_recovers(status):
	statuses = iter([status, 200])
	with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(next(statuses)))) as client:
		with patch('utils.http.time.sleep') as sleep:
			response = request_with_retry(client, 'POST', 'https://example.com/checkin')
	assert response.status_code == 200
	sleep.assert_called_once_with(1)


@pytest.mark.parametrize('status', [200, 400, 401, 403, 409, 501])
def test_permanent_http_response_is_not_retried(status):
	with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(status))) as client:
		with patch('utils.http.time.sleep') as sleep:
			assert request_with_retry(client, 'GET', 'https://example.com/self').status_code == status
	sleep.assert_not_called()


def test_network_error_recovers():
	attempts = 0

	def handler(request):
		nonlocal attempts
		attempts += 1
		if attempts == 1:
			raise httpx.ReadTimeout('temporary timeout', request=request)
		return httpx.Response(200)

	with httpx.Client(transport=httpx.MockTransport(handler)) as client:
		with patch('utils.http.time.sleep'):
			assert request_with_retry(client, 'GET', 'https://example.com').status_code == 200
	assert attempts == 2


def test_network_error_stops_after_three_attempts():
	def handler(request):
		raise httpx.ConnectError('offline', request=request)

	with httpx.Client(transport=httpx.MockTransport(handler)) as client:
		with patch('utils.http.time.sleep') as sleep, pytest.raises(httpx.ConnectError):
			request_with_retry(client, 'GET', 'https://example.com')
	assert sleep.call_count == 2


def test_server_error_stops_after_three_attempts():
	with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(503))) as client:
		with patch('utils.http.time.sleep') as sleep:
			assert request_with_retry(client, 'GET', 'https://example.com').status_code == 503
	assert sleep.call_count == 2


@pytest.mark.parametrize('header, expected', [('10', 10), ('999', 60), ('-1', 0), ('invalid', 2), ('', 2)])
def test_retry_after_seconds_are_bounded(header, expected):
	assert retry_delay(httpx.Response(429, headers={'Retry-After': header}), 2) == expected


def test_retry_after_http_date():
	retry_at = datetime.now(timezone.utc) + timedelta(seconds=30)
	response = httpx.Response(429, headers={'Retry-After': format_datetime(retry_at, usegmt=True)})
	assert 28 <= retry_delay(response, 1) <= 30


def test_retry_after_is_used_by_request():
	statuses = iter([429, 200])
	with httpx.Client(
		transport=httpx.MockTransport(lambda request: httpx.Response(next(statuses), headers={'Retry-After': '20'}))
	) as client:
		with patch('utils.http.time.sleep') as sleep:
			request_with_retry(client, 'GET', 'https://example.com')
	sleep.assert_called_once_with(20)
