# Status Report

## Endpoint Checks

1. **https://httpbin.org/status/200**
   - Status: 200
   - Latency: 770 ms
   - Size: 0 bytes

2. **https://httpbin.org/status/503**
   - Status: 503 (failed on first attempt)
   - Status: 503 (failed on retry)
   - Latency: 778 ms (first attempt)
   - Latency: 781 ms (retry)
   - Size: 0 bytes

3. **https://api.github.com**
   - Status: 200
   - Latency: 111 ms
   - Size: 2396 bytes

## Summary
- The first and third endpoints were successful with a 200 status.
- The second endpoint failed with a 503 status on both attempts.