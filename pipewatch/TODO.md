# Delivery outcomes

## [x] Landing page and demo phone login
- [x] Before the dashboard, add a simple landing/welcome page: project name, a one-line explanation of what the app does (“Know if your pipeline has a leak, instantly”), and a clear “Get Started” or “Check My Pipeline” button. Keep it visual and minimal — large icons, minimal text.
- [x] Add a simple login flow appropriate for a farmer user base: phone number entry + OTP verification (mock the OTP for now, doesn’t need real SMS). Avoid email/password — assume the user may not have or regularly check email. Keep the login screen to 1–2 steps max, large touch-friendly input fields.
- [x] The OTP must clearly be demo-only; use a visible mock code, do not send real SMS, and do not treat the mock flow as production authentication.

## [x] English, Tamil, and Hindi language switching
- [x] Add a language selector accessible from the landing page and from within the dashboard.
- [x] Support English, Tamil, and Hindi to start, structured so more languages can be added easily later.
- [x] All dashboard text, statuses, and alerts must be translatable, not just UI chrome — e.g. “Healthy” / “Possible Leak” / “Confirmed Leak” need translated equivalents, not just labels like “Node” or “Battery.”

## [x] Farmer-first pipeline status, location, and optional technical details
- [x] Make the overall pipe status the single most prominent thing on screen when the dashboard loads — one big, unmistakable visual (color + icon + short text) answering “is everything okay or not,” before any per-node detail.
- [x] Reduce reliance on raw numbers and percentages as the primary way of communicating status — lead with icons, color, and short plain-language text (e.g. “Pipe is healthy” / “Possible leak detected near Point 2” / “Leak confirmed — inspection needed”) with confidence %, sparkline history, and technical readings moved into a secondary “Details” or “Technical View” that’s tucked behind a tap/expand, not shown by default.
- [x] Increase touch target sizes and font sizes throughout, assuming this may be used on a budget Android phone, possibly in bright outdoor sunlight — high contrast, large clear text.
- [x] Keep the zone/sequence map (Node 1 -> 2 -> 3), but simplify its labels for the default view and move technical readouts (confidence %, “Inlet/Point 02/In Line” labels) into the expandable detail view.
- [x] Keep the existing color logic — green for healthy, amber for possible leak, red for confirmed leak — and make possible-leak and confirmed-leak tiers visibly distinct, with confirmed leak more urgent.
- [x] Show a low-battery warning as its own visible signal, separately from leak status; keep the battery percentage and health meter in the expanded technical details.

## [x] Sensor readings, history, and polling
- [x] Each node packet matches `{ node_id, timestamp, status, confidence, battery }`; `status` is `healthy`, `possible_leak`, or `confirmed_leak`; confidence and battery are 0–100 percentages.
- [x] Keep 2–3 nodes per pipeline section in sequence (Node 1 -> Node 2 -> Node 3) and visually show each node’s status on the simplified route.
- [x] Keep a history panel per node with the last 15–20 readings available inside that node’s expandable details, with visible confidence and battery trends.
- [x] Keep realistic mock data matching the packet shape, structured so it can be swapped for a local API/JSON source wired separately.
- [x] Auto-refresh with polling every few seconds; updating mock data on each poll is acceptable.

## [x] Accessible responsive implementation
- [x] Use React and use lucide-react for all interface icons; do not use another icon library.
- [x] Keep the experience as a single page, with no real SMS service, backend authentication, or email/password login in this prototype.
- [x] Make the layout responsive, prioritizing a budget phone and remaining reasonable on laptop screens.
- [x] Prioritize legibility and plain language for a farmer without technical background; a glance should explain whether there is a problem and approximately where, without requiring percentages, graphs, or jargon. Preserve technical details behind an explicit tap/expand.
