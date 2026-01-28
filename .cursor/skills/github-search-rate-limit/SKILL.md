---
name: github-search-rate-limit
description: Handle GitHub Search API rate limiting end-to-end, including primary and secondary limits, retry/backoff, concurrency control, caching, fallback, and token expiry warnings using GITHUB_TOKEN and GITHUB_TOKEN_EXPIRES_AT. Use when implementing GitHub search clients or skills that must be resilient to rate limits and provide user guidance for token renewal.
---

# GitHub Search Rate Limit Handling

## Overview

Provide a reusable workflow to build GitHub Search API clients that survive primary and secondary rate limits, implement backoff and retry, enforce concurrency, cache results, and warn users when their `GITHUB_TOKEN` is expiring based on `GITHUB_TOKEN_EXPIRES_AT`.

## Required Inputs

- `GITHUB_TOKEN` from env or explicit parameter.
- `GITHUB_TOKEN_EXPIRES_AT` in ISO 8601 (preferred), or explicit `tokenExpiresAt` parameter.
- Search context: REST vs GraphQL, search type (`code`, `repos`, `issues`), private repo scope.

## Workflow

### 1. Gather context and defaults

Confirm:

- Endpoint type: REST search (default) or GraphQL.
- Search type and expected volume.
- Whether private repos must be searched.

Set defaults unless provided:

- `expiryWarnDays: 14`
- `maxRetries: 3`
- `baseBackoffMs: 1000`
- `maxBackoffMs: 60000`
- `maxWaitMs: 60000`
- `concurrency: 2`
- `cacheTtlMs: 60000`
- `enableFallback: true`

### 2. Token ingestion and expiry checks

- Resolve token: `options.token` → `GITHUB_TOKEN` env.
- Resolve expiry: `options.tokenExpiresAt` → `GITHUB_TOKEN_EXPIRES_AT` env.
- If expiry is missing, warn once and continue.
- If expired, return a clear error and guide renewal.
- If expiring soon (<= 14 days), warn with renewal steps.

Renewal guidance (include in warnings):

- GitHub: Settings → Developer settings → Personal access tokens → Fine-grained tokens.
- Permissions: read-only, scope to public repos or selected private repos.

### 3. Request execution and headers

- Include `Authorization: Bearer <token>`.
- Set `Accept: application/vnd.github+json`.
- Capture headers on every response for rate limit metadata.

### 4. Rate limit detection

Primary rate limit (standard):

- HTTP 403/429 with `X-RateLimit-Remaining: 0` or `X-RateLimit-Reset`.

Secondary rate limit:

- Response body mentions "secondary rate limit" or `Retry-After` header.

Normalize as:

- `type: "primary" | "secondary" | "none"`
- `resetAt`, `remaining`, `retryAfterMs`

### 5. Backoff and retry

- Primary: wait until `resetAt`, capped by `maxWaitMs`.
- Secondary: exponential backoff with jitter.
- Respect `maxRetries`. If exceeded, return a clear rate limit error.

### 6. Concurrency and queue control

- Use a semaphore to limit in-flight requests.
- De-duplicate identical queries to avoid extra load.
- On rate limit, pause queue and retry after wait.

### 7. Cache and fallback

- Cache results by `query + options` for `cacheTtlMs`.
- Optional fallback when `searchType: code` hits limits:
  - Try `repos` or `issues`, mark `degraded: true`.

### 8. Output and metadata

Return:

- `items` with results.
- `meta` containing `rateLimit`, `retries`, `waitMs`, `degraded`, and `tokenExpiry`.

### 9. Security and logging

- Never log or persist raw tokens.
- Do not write tokens to files or commit to git.

## Pseudocode

```text
resolveToken()
resolveExpiry()
if expired -> error + renewal guidance
if expiringSoon -> warn

for attempt in 0..maxRetries:
  if cache hit -> return cached
  response = callGitHubSearch()
  status = parseRateLimit(response)
  if status.type == none -> cache and return
  waitMs = computeWait(status)
  if attempt == maxRetries -> error
  sleep(waitMs)
```

## Error Messages

- Missing token: explain how to set `GITHUB_TOKEN`.
- Expired token: instruct renewal and suggest setting `GITHUB_TOKEN_EXPIRES_AT`.
- Rate limit exceeded: include wait time and retry policy.
