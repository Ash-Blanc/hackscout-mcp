# W1 gallery extraction summary

## Root cause

Live gallery calls could raise transport/DNS exceptions. More importantly, a completed
but empty live extraction could fall through to stored submissions and present cached
cards as though they were current live results.

## Changes

- `gallery_extraction.py` validates absolute gallery URLs, converts client failures to
  structured errors, and treats a verified empty gallery as `ok: true`, `count: 0`
  with an explicit message. Live responses now include only records observed in that
  extraction, rather than older cached records.
- `firecrawl_client.py` and `tinyfish_client.py` validate endpoint URLs and return
  structured transport/response failures for DNS, malformed URLs, and bad JSON.
- `tests/test_gallery_extraction.py` covers markdown parsing, empty-gallery cache
  isolation, extractor exceptions, and invalid gallery URLs.

## Residual risks

Third-party extractors may change their API contracts or return incomplete rendered
markdown. A successful empty response is treated as the public gallery state at the
time of the check; operators should retry later if a platform outage is suspected.
