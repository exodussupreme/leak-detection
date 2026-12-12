# Field Flow — Pipeline Watch

A phone-first irrigation pipeline dashboard. It opens with a simple welcome page, offers a two-step phone + demo OTP flow, and shows the pipeline status in plain language. English, Tamil and Hindi are available from the welcome screen and dashboard. The OTP is `123456`; this is only a UI demo—no SMS is sent and no phone number is transmitted or stored.

## Run locally

```sh
npm install
npm run dev
```

The typed translations live in `src/i18n/translations.ts`. Add a language by extending `Language`, supplying every `DashboardCopy` entry, and adding its locale/name.

## Connect a local sensor endpoint

The default feed is realistic mock data, refreshed every five seconds. The optional local adapter requests `/api/sensors` and expects a JSON array shaped like this:

```json
[
  {
    "node_id": "N-01",
    "timestamp": "2026-10-07T18:30:00.000Z",
    "status": "healthy",
    "confidence": 98,
    "battery": 84
  }
]
```

`status` must be `healthy`, `possible_leak`, or `confirmed_leak`; `confidence` and `battery` are numbers from 0 to 100. The adapter validates packets and keeps an 18-reading history per node in the browser. When the endpoint is ready, change the provider binding at the bottom of `src/data/sensorData.ts` from `mockSensorDataSource` to `localJsonSensorDataSource` (and update the relative URL if needed). The dashboard components do not need to change.
