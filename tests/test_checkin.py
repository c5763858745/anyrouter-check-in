from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

import checkin
from utils.config import AccountConfig, AppConfig, ProviderConfig, RetryConfig


@pytest.fixture
def provider():
	return ProviderConfig(name='test', domain='https://example.com')


@pytest.fixture
def account():
	return AccountConfig(username='test-user', password='test-password', provider='test')


@pytest.mark.parametrize(
	'status, payload, expected',
	[
		(200, {'success': True}, True),
		(200, {'ret': 1}, True),
		(200, {'code': 0}, True),
		(200, {'success': False, 'code': 0, 'message': 'denied'}, False),
		(200, {'success': False, 'message': '今日已签到'}, True),
		(400, {'success': False, 'message': 'Already checked in today'}, True),
		(409, {'message': '重复签到'}, True),
		(403, {'message': 'already signed'}, False),
		(200, {'success': 'false'}, False),
		(200, [], False),
		(200, {}, False),
	],
)
def test_checkin_response_validation(provider, status, payload, expected):
	with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(status, json=payload))) as client:
		assert checkin.execute_check_in(client, 'test', provider, {}) is expected


def test_html_containing_success_is_not_a_success(provider):
	with httpx.Client(
		transport=httpx.MockTransport(lambda request: httpx.Response(200, text='<html>success: false</html>'))
	) as client:
		assert checkin.execute_check_in(client, 'test', provider, {}) is False


@pytest.mark.parametrize(
	'payload, expected',
	[
		({'success': True, 'data': {'access_token': 'jwt-token'}}, {'Authorization': 'Bearer jwt-token'}),
		({'success': True, 'data': {'id': 123}}, {'new-api-user': '123'}),
		({'success': False, 'message': 'wrong password'}, None),
		([], None),
	],
)
def test_password_login(provider, account, payload, expected):
	with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload))) as client:
		if expected is None:
			with pytest.raises(checkin.NonRetryableCheckInError):
				checkin.login_with_password(client, 'test', provider, account)
		else:
			assert checkin.login_with_password(client, 'test', provider, account) == expected


async def test_login_uses_same_browser_headers(provider, account):
	seen = []

	def handler(request):
		seen.append(request)
		if request.url.path.endswith('/login'):
			return httpx.Response(200, json={'success': True, 'data': {'access_token': 'test-token'}})
		if request.url.path.endswith('/self'):
			return httpx.Response(200, json={'success': True, 'data': {'quota': 500000, 'used_quota': 0}})
		return httpx.Response(200, json={'success': True})

	with httpx.Client(transport=httpx.MockTransport(handler)) as client:
		with patch('checkin.httpx.Client', return_value=client):
			result = await checkin.check_in_account_once(account, 0, AppConfig(providers={'test': provider}))
	assert result[0] is True
	assert seen[0].headers['User-Agent'] == checkin.USER_AGENT
	assert seen[0].headers['Origin'] == provider.domain
	assert seen[1].headers['Authorization'] == 'Bearer test-token'
	assert 'zstd' not in seen[0].headers['Accept-Encoding']


async def test_failed_user_info_does_not_confirm_automatic_checkin(provider, account):
	provider.sign_in_path = None
	with (
		patch('checkin.prepare_cookies', new=AsyncMock(return_value={})),
		patch('checkin.login_with_password', return_value={}),
		patch('checkin.get_user_info', return_value={'success': False, 'error': 'HTTP 403'}),
	):
		result = await checkin.check_in_account_once(account, 0, AppConfig(providers={'test': provider}))
	assert result[0] is False


async def test_account_retries_until_success(provider, account, monkeypatch):
	monkeypatch.setenv('CHECKIN_MAX_ATTEMPTS', '3')
	monkeypatch.setenv('CHECKIN_RETRY_DELAY', '15')
	expected = (True, {'success': True}, {'success': True})
	with patch('checkin.check_in_account_once', new=AsyncMock(side_effect=[(False, None, None), expected])) as attempt:
		with patch('checkin.asyncio.sleep', new=AsyncMock()) as sleep:
			assert await checkin.check_in_account(account, 0, AppConfig(providers={'test': provider})) == expected
	assert attempt.call_count == 2
	sleep.assert_awaited_once_with(15)


async def test_browser_launch_error_retries_are_bounded(provider, account, monkeypatch):
	monkeypatch.setenv('CHECKIN_MAX_ATTEMPTS', '3')
	monkeypatch.setenv('CHECKIN_RETRY_DELAY', '15')
	with patch(
		'checkin.check_in_account_once', new=AsyncMock(side_effect=RuntimeError('browser unavailable'))
	) as attempt:
		with patch('checkin.asyncio.sleep', new=AsyncMock()) as sleep:
			assert await checkin.check_in_account(account, 0, AppConfig(providers={'test': provider})) == (
				False,
				None,
				None,
			)
	assert attempt.call_count == 3
	assert [call.args[0] for call in sleep.await_args_list] == [15, 30]


@pytest.mark.parametrize('successes, expected_exit', [([True, True], 0), ([True, False], 1), ([False, False], 1)])
async def test_main_exit_code_reports_partial_failure(account, successes, expected_exit):
	with (
		patch('checkin.AppConfig.load_from_env', return_value=AppConfig(providers={})),
		patch('checkin.load_accounts_config', return_value=[account, account]),
		patch('checkin.load_balance_hash', return_value=None),
		patch('checkin.check_in_account', new=AsyncMock(side_effect=[(success, None, None) for success in successes])),
		patch('checkin.notify.push_message'),
		pytest.raises(SystemExit) as exit_info,
	):
		await checkin.main()
	assert exit_info.value.code == expected_exit


@pytest.mark.parametrize(
	'attempts, delay, expected',
	[('5', '20', (5, 20)), ('0', '-1', (3, 15)), ('bad', '999', (3, 15)), ('', '', (3, 15))],
)
def test_retry_config_validation(monkeypatch, attempts, delay, expected):
	monkeypatch.setenv('CHECKIN_MAX_ATTEMPTS', attempts)
	monkeypatch.setenv('CHECKIN_RETRY_DELAY', delay)
	config = RetryConfig.load_from_env()
	assert (config.max_attempts, config.retry_delay) == expected


async def test_waf_waits_for_cookies_after_navigation_timeout():
	page = MagicMock()
	page.goto = AsyncMock(side_effect=PlaywrightTimeoutError('navigation timeout'))
	context = MagicMock()
	context.new_page = AsyncMock(return_value=page)
	context.cookies = AsyncMock(
		side_effect=[
			[],
			[
				{'name': 'acw_tc', 'value': 'ready'},
				{'name': 'extra_waf_cookie', 'value': 'also-required'},
				{'name': 'empty_cookie', 'value': ''},
			],
		]
	)
	context.close = AsyncMock()
	playwright = MagicMock()
	playwright.chromium.launch_persistent_context = AsyncMock(return_value=context)
	manager = MagicMock()
	manager.__aenter__ = AsyncMock(return_value=playwright)
	manager.__aexit__ = AsyncMock(return_value=False)
	with patch('checkin.async_playwright', return_value=manager), patch('checkin.asyncio.sleep', new=AsyncMock()):
		assert await checkin.get_waf_cookies_with_playwright('test', 'https://example.com/login', ['acw_tc']) == {
			'acw_tc': 'ready',
			'extra_waf_cookie': 'also-required',
		}
	context.close.assert_awaited_once()
	page.goto.assert_awaited_once_with('https://example.com/login', wait_until='domcontentloaded', timeout=30000)


async def test_waf_context_closes_when_page_creation_fails():
	context = MagicMock()
	context.new_page = AsyncMock(side_effect=RuntimeError('page failed'))
	context.close = AsyncMock()
	playwright = MagicMock()
	playwright.chromium.launch_persistent_context = AsyncMock(return_value=context)
	manager = MagicMock()
	manager.__aenter__ = AsyncMock(return_value=playwright)
	manager.__aexit__ = AsyncMock(return_value=False)
	with patch('checkin.async_playwright', return_value=manager):
		assert await checkin.get_waf_cookies_with_playwright('test', 'https://example.com/login', ['acw_tc']) is None
	context.close.assert_awaited_once()


@pytest.mark.parametrize('status', [400, 401, 403, 404, 405, 422])
def test_login_permanent_http_errors_are_not_retried(provider, account, status):
	with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(status))) as client:
		with pytest.raises(checkin.NonRetryableCheckInError, match=f'HTTP {status}'):
			checkin.login_with_password(client, 'test', provider, account)


async def test_html_login_stops_account_retry_and_closes_client(provider, account, monkeypatch):
	monkeypatch.setenv('CHECKIN_MAX_ATTEMPTS', '3')
	requests = []

	def handler(request):
		requests.append(request)
		return httpx.Response(200, text='<html>verification required</html>', headers={'Content-Type': 'text/html'})

	client = httpx.Client(transport=httpx.MockTransport(handler))
	with (
		patch('checkin.prepare_cookies', new=AsyncMock(return_value={})),
		patch('checkin.httpx.Client', return_value=client),
		patch('checkin.asyncio.sleep', new=AsyncMock()) as sleep,
	):
		assert await checkin.check_in_account(account, 0, AppConfig(providers={'test': provider})) == (
			False,
			None,
			None,
		)
	assert len(requests) == 1
	sleep.assert_not_awaited()
	assert client.is_closed


@pytest.mark.parametrize(
	'payload',
	[
		{'success': False, 'message': 'Too many requests, try again later'},
		{'success': False, 'message': '操作频繁，请稍后重试'},
	],
)
def test_temporary_business_login_error_can_retry(provider, account, payload):
	with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload))) as client:
		assert checkin.login_with_password(client, 'test', provider, account) is None


def test_temporary_http_login_error_can_retry(provider, account):
	with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(503))) as client:
		with patch('utils.http.time.sleep'):
			assert checkin.login_with_password(client, 'test', provider, account) is None
