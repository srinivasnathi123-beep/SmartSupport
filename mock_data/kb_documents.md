## API Rate Limiting
The API allows 1000 calls per hour by default and applies an 800-call burst throttling guard. For HTTP 429 responses, use exponential backoff, reduce concurrent workers, and verify customer-specific rate limit configuration.

## OAuth Token Management
OAuth token expiry can be resolved by rotating credentials, updating the webhook secret, and confirming the March configuration flag for extended token lifetime is enabled.

## Dispatch Job Scheduler
The dispatch scheduler can hit a nightly maintenance race condition. The standard fix is enabling the scheduler safety config flag and rerunning missed dispatch jobs after maintenance completes.

## FedEx Integration
FedEx API integrations normally return carrier status codes, rating responses, and tracking updates. Retry transient carrier errors and verify account credentials before escalating.

## v4.2 SDK Batch Endpoint
In v4.2, carrier_metadata changed from a string to a nested object. Update SDK clients to send the new object schema before calling the batch endpoint.
