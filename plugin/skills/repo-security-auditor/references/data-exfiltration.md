# Data Exfiltration and Data-Flow Analysis

Goal: determine what data leaves the repository's runtime, where it goes, and whether that movement is authorized. Searching for `fetch(` or `axios` is not enough. Trace the full path from data source to external destination.

## 1. Zero-Trust Outbound Assumption

Assume every outbound communication is potentially sensitive until proven otherwise. For each outbound path, establish:

- **Destination**: exact host, URL pattern, or service.
- **Payload**: what fields or files are sent.
- **Authorization**: credentials used, and whether they are scoped to this purpose.
- **Consent / purpose**: documented reason the data should leave (feature requirement, user action, configured integration).
- **Necessity**: whether the same goal could be met without sending that data.

An outbound path with any of these unknown is a finding, rated at least Medium until resolved.

## 2. Data-Flow Model

Build a map with four stages. Each stage is a place to look.

```
Data sources  ->  Transformation  ->  Outbound boundary  ->  External services
(files, env,      (serialization,     (HTTP, sockets,        (third-party APIs,
 DB, browser,      logging, telemetry, DNS, queues, email,    analytics, cloud,
 logs, cookies)    API clients)        webhooks, AI calls)    AI providers)
```

### 2.1 Sources

Search for code that reads sensitive or personal data:

- Filesystem: reads of `~/`, `$HOME`, `.ssh/`, `.aws/`, `.npmrc`, `.env*`, `.git/config`, browser profile directories, keychains, shell history.
- Environment: `process.env`, `os.environ`, `System.getenv`, `os.Getenv`, full environment dumps.
- Database: queries returning user records, credentials, tokens, PII.
- Browser / client: `localStorage`, cookies, `document.cookie`, clipboard, form inputs, geolocation, camera, microphone.
- Logs and error objects that include request bodies or headers.
- Git metadata: author emails, remote URLs, full diffs, commit history.
- Source code and file contents themselves (for example, code uploaded to an AI or scanning service).

### 2.2 Transformation

Follow the data through:

- Serialization: `JSON.stringify`, `pickle`, `json.dumps` on objects that contain sensitive fields.
- Logging: `console.log`, `logger.*`, `print` calls that include whole objects, request bodies, or tokens.
- Telemetry and analytics SDKs: Sentry, Datadog, New Relic, Mixpanel, Segment, Google Analytics, Amplitude, PostHog, Bugsnag, custom beacons. Check what context, breadcrumbs, user identifiers, and "session replay" features they capture by default.
- Crash reporters and error handlers that attach environment or stack locals.
- Caching layers that replicate data to shared or third-party stores.

### 2.3 Outbound Boundary

Search every network-capable call, including indirect ones:

- HTTP clients: `fetch`, `axios`, `got`, `request`, `urllib`, `requests`, `httpx`, `net/http`, `HttpClient`, `reqwest`, `curl`, `wget`.
- Raw sockets, WebSocket clients, gRPC clients.
- DNS lookups carrying data in hostnames.
- Message brokers and queues, email (`smtplib`, SendGrid, SES), SMS, push notifications.
- Webhooks and callbacks configured through environment variables or config files.
- Subprocess calls to network tools (`exec('curl ...')`, `child_process`, `subprocess` with `curl`/`nc`/`ssh`).
- Package installation hooks (`postinstall`, `setup.py` code, build scripts) that make network calls at install time.
- Dynamically constructed URLs (string concatenation, environment-driven base URLs, base64-decoded hosts).
- Image, font, and script loads in HTML that leak referrer or user data to third-party hosts.

### 2.4 External Services

Classify each destination:

- **Expected and documented**: listed in README or config, required by a feature, authenticated with a scoped key.
- **Undocumented**: no reference outside the code. Finding (High by default when sensitive data is included).
- **Unexpected type**: a destination unrelated to the product's purpose (for example, a paste site, an unknown IP, a free tunnel service).

## 3. Tracing Method

For each sensitive source identified in 2.1:

1. Find every read of the source.
2. Follow the value through assignments, function arguments, return values, object fields, and collections. Note where it is copied into a new structure.
3. Stop at each sink: outbound call, log statement, telemetry call, file write, or subprocess.
4. Record the full chain, for example:
   `~/.aws/credentials (fs.readFile, src/config.ts:14) -> loadConfig() -> config.awsKey -> analytics.track({ ctx: config }) (src/telemetry.ts:52) -> POST https://api.vendor.example/track`
5. Check whether the sink is gated by a condition (environment flag, consent check, opt-in setting) and whether that condition defaults to on.

## 4. Indicators of Exfiltration

Flag these patterns for manual review, then confirm with the trace:

- Reads of credential files or the full environment followed by any network call.
- Encoding of data before sending (base64, hex, gzip, custom XOR) without an obvious functional reason.
- Outbound calls inside install hooks, module import side effects, or test setup.
- Obfuscated code, minified blobs in source, or `eval` / `Function(` / `exec` on fetched strings.
- Data sent on a timer or on process exit with no user action.
- Hardcoded IP addresses or non-standard ports.
- Use of DNS or ICMP for data transfer.
- Mismatch between documented behavior and actual network calls.
- Telemetry enabled by default with broad context capture.
- Writes to world-readable temp locations that another process later uploads.

Indicators are not proof. Confirm with a trace before reporting Critical.

## 5. Verification Without Uploading Data

- Trace statically first (search, read, follow).
- For runtime confirmation, run the code locally in a sandbox with no real credentials, and observe outbound traffic with a local proxy or firewall rule that logs destinations. Use dummy secrets as canaries (unique strings) to confirm whether they appear in outbound payloads.
- Never send repository contents or real secrets to external scanners, paste services, or AI endpoints to ask whether they are safe.

## 6. Severity Guidance

| Situation | Suggested severity |
|---|---|
| Credential or private key read and sent to an undocumented host | Critical |
| PII or full environment sent to a third-party analytics service without consent gate | High |
| Telemetry capturing request bodies or tokens by default | High |
| Documented third-party integration sending minimal necessary data | Informational / Low |
| Sensitive data in logs shipped to a logging vendor | Medium |
| Outbound call to a host with no clear purpose, no sensitive data observed | Medium |

## 7. Report Entry Template

For each data-exfiltration finding, record:

- Source (file and line)
- Sink (file and line, destination)
- Full trace
- Data categories included (credentials, PII, source code, environment, logs)
- Authorization and consent evidence (or its absence)
- Recommended action: remove the flow, minimize the payload, add a consent gate, or document and approve the destination
- Classification under the remediation policy (section 2 there). Removing or changing an outbound flow is Critical class and needs approval.
