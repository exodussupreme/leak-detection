# Implementation plan — Field Flow / Pipeline Watch

## Product and implementation

A phone-first React dashboard for an irrigation operator monitoring vibration-based underground pipe sensors. The opening route is a minimal welcome screen, followed by a two-step phone-number / mock-OTP flow and a plain-language pipeline status screen. The OTP is explicitly demo-only: code `123456`, no SMS is sent, no phone number is transmitted or persisted, and no production authentication is implied. English, Tamil, and Hindi can be selected on both the welcome/login screens and inside the dashboard. An extensible typed copy catalog localizes the full experience, including statuses, alerts, battery notices, sequence labels, form errors, chart descriptions, details, and accessibility text.

Continue using realistic mock packets matching `{ node_id, timestamp, status, confidence, battery }` with allowed statuses `healthy`, `possible_leak`, `confirmed_leak` and 0–100 confidence/battery values. Keep the async replaceable data-access layer and five-second polling. A large overall state panel is the first dashboard message: green for healthy, amber for a possible leak, and stronger red for a confirmed leak, each with a status icon, translated sentence, and nearby numbered point. Keep the Node 1 → Node 2 → Node 3 route visualization, but default to simple point numbers and localized short statuses. Show battery warnings independently of leak state in the default view. Hide node IDs, confidence/battery percentages, packet timestamps, position terms (inlet/in line/outlet), sparkline and readings until the user taps a large “Details” control for the relevant node. Each details panel retains an 18-reading history with separate confidence and battery trends.

Optimize for budget Android phone use and outdoor readability: mobile-first reflow, high-contrast text, a 16px-or-larger base size, generous touch targets (at least 48px for key controls), accessible language labels, meaningful status text in addition to color, and reduced-motion support. Use React, TypeScript and lucide-react only for interface icons. There is no backend, real authentication, SMS, database or geography service in this prototype.

## Project structure

- `src/main.tsx` — React entry point and stylesheet import.
- `src/App.tsx` — welcome/login/dashboard view state, data polling, overall status, battery notices, and localized composition.
- `src/i18n/translations.ts` — typed, extensible English/Tamil/Hindi UI text and locale mapping.
- `src/data/sensorData.ts` — packet schema, mock polling/history and ready-to-wire local JSON provider.
- `src/components/PipelineSequence.tsx` — accessible horizontal route map with numbered stations and status icons.
- `src/components/NodeCard.tsx` — plain-language collapsed node status and separately expandable technical readings, battery details, and history.
- `src/index.css` — high-contrast mobile-first design tokens, status/battery semantics, touch sizing, responsive layout and reduced-motion behavior.
- `public/manus-routes.json` — the single `/` route declaration.
- `README.md` — local run and sensor JSON integration instructions.
- `TODO.md` — the complete product acceptance criteria for this revision.

Build and serve through the existing React/Vite project on configured Preview port 3000. Keep app/API URLs relative. Keep the previous project brand, irrigation-green signature, and status color ordering while prioritizing simple language and easy field operation over technical density.

## Design direction

- **Design Movement:** Farmer-first field-service tool: rural utility, solar-telemetry simplicity, and large print control labels rather than a dense industrial console.
- **Core Principles:** One clear answer first; rough location before metrics; technical evidence only on demand; language and sunlight accessibility.
- **Color Philosophy:** Pale warm field-paper canvas and deep ink text support glare-resistant, high-contrast scanning. Irrigation green means pipe OK; golden amber is a warning/possible leak; bold saturated red means confirmed leak and demands attention. Battery stays in a separate ochre/gold notice treatment so power and water problems cannot be confused. Icons and translated labels accompany all color coding.
- **Layout Paradigm:** Mobile-first single column. The welcome action is the hero. The dashboard leads with one full-width, oversized overall status card; a simple horizontal/scrollable numbered pipeline strip identifies where; large, short node cards follow. Device metrics/history open inside each node card only when requested.
- **Signature Elements:** A large friendly water/field glyph; an intuitive connected route line linking numbered points; distinct leaf/amber/alarm treatments that remain clear without reading a percentage.
- **Interaction Philosophy:** Language is always in reach. A short phone-then-code demonstration requires only one input at a time; it discloses that no SMS is sent. On the dashboard, one tap reveals a single node’s technical data; no hidden gesture is required.
- **Animation:** Calm 160–220ms expand/collapse and refresh transitions. One brief emphasis for a confirmed-leak banner; no flashing. Respect `prefers-reduced-motion`.
- **Typography System:** Large system sans text with Tamil and Devanagari-capable fallback stacks; 16px base text, 24–32px primary status, and comfortably readable translated labels. Use tabular figures only within expanded technical details.
- **Brand Essence:** A simple, multilingual pipe check for irrigation farmers that says whether to keep working or where to look. Personality: reassuring, direct, dependable.
- **Brand Voice:** Short, practical, and non-technical. Examples: “Know if your pipeline has a leak, instantly.” and “Possible leak near Point 2.”
- **Wordmark & Logo:** Keep the compact FIELD/FLOW lockup and two-line flowing-water glyph as a recognizable mark, paired with generous quiet space.
- **Signature Brand Color:** Deep irrigation leaf `#2F6B48`, reserved for healthy flow and the Field Flow brand.
