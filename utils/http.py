"""对临时网络错误和服务端错误进行有限重试。"""

import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import httpx

RETRYABLE_STATUS_CODES = {408, 425, 429, 500, 502, 503, 504}
MAX_ATTEMPTS = 3
MAX_RETRY_DELAY = 60


def retry_delay(response: httpx.Response, attempt: int) -> float:
	"""支持 Retry-After 秒数或 HTTP 日期，并限制最长等待时间。"""
	retry_after = response.headers.get('Retry-After', '')
	try:
		delay = float(retry_after)
	except ValueError:
		try:
			retry_at = parsedate_to_datetime(retry_after)
			delay = (retry_at - datetime.now(timezone.utc)).total_seconds()
		except (ValueError, TypeError, OverflowError):
			delay = 2 ** (attempt - 1)
	return max(0, min(delay, MAX_RETRY_DELAY))


def request_with_retry(client: httpx.Client, method: str, url: str, **kwargs) -> httpx.Response:
	"""账号级重试负责重新认证；这里仅重试传输错误与临时 HTTP 错误。"""
	for attempt in range(1, MAX_ATTEMPTS + 1):
		try:
			response = client.request(method, url, **kwargs)
		except (httpx.TransportError, httpx.DecodingError) as exc:
			if attempt == MAX_ATTEMPTS:
				raise
			delay = 2 ** (attempt - 1)
			print(f'[RETRY] {method}: {type(exc).__name__}, retrying in {delay}s ({attempt}/{MAX_ATTEMPTS})')
		else:
			if response.status_code not in RETRYABLE_STATUS_CODES or attempt == MAX_ATTEMPTS:
				return response
			delay = retry_delay(response, attempt)
			print(f'[RETRY] {method}: HTTP {response.status_code}, retrying in {delay:g}s ({attempt}/{MAX_ATTEMPTS})')
			response.close()
		time.sleep(delay)
	# MAX_ATTEMPTS 为正数，所有分支均在最后一次尝试时返回或抛出异常。
	raise RuntimeError('HTTP retry attempts exhausted')
