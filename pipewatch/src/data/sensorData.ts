export type LeakStatus = 'healthy' | 'possible_leak' | 'confirmed_leak';

/** Wire packet shape shared with a local sensor API or JSON source. */
export interface SensorPacket {
  node_id: string;
  timestamp: string;
  status: LeakStatus;
  confidence: number;
  battery: number;
}

export interface SensorNode {
  current: SensorPacket;
  /** Oldest to newest; the UI charts the latest 18 packets. */
  history: SensorPacket[];
}

export interface SensorDataProvider {
  getNodes(): Promise<SensorNode[]>;
}

const HISTORY_SIZE = 18;
const POLL_CONFIDENCE_WAVE = [0, -2, 1, -1, 2, 0, -1, 1, -3, 1, 2, -1, 0, 2, -2, 1, 0, 0];

// ISSUE 12: Retry and timeout configuration for API calls
const MAX_RETRIES = 3;
const RETRY_DELAY_MS = 1000;
const FETCH_TIMEOUT_MS = 10000;

const seedNodes: SensorPacket[] = [
  { node_id: 'N-01', timestamp: '', status: 'healthy', confidence: 98, battery: 19 },
  { node_id: 'N-02', timestamp: '', status: 'possible_leak', confidence: 72, battery: 82 },
  { node_id: 'N-03', timestamp: '', status: 'confirmed_leak', confidence: 96, battery: 64 },
];

const historyByNode = new Map<string, SensorPacket[]>();
let latestPackets: SensorPacket[] = [];
for (const [nodeIndex, seed] of seedNodes.entries()) {
  const now = Date.now();
  const history = Array.from({ length: HISTORY_SIZE }, (_, index) => {
    const age = HISTORY_SIZE - index - 1;
    const confidenceRise = nodeIndex === 1 ? age * 1.05 : 0;
    const confidence = Math.min(100, Math.max(0, seed.confidence + POLL_CONFIDENCE_WAVE[index] - confidenceRise));
    const battery = Math.min(100, Math.max(0, seed.battery + age * (nodeIndex === 0 ? 0.52 : 0.14)));
    return {
      ...seed,
      timestamp: new Date(now - age * 5 * 60_000).toISOString(),
      confidence: Math.round(confidence),
      battery: Math.round(battery * 10) / 10,
    };
  });
  historyByNode.set(seed.node_id, history);
  latestPackets.push({ ...history[history.length - 1] });
}

function isSensorPacket(value: unknown): value is SensorPacket {
  if (!value || typeof value !== 'object') return false;
  const packet = value as Record<string, unknown>;
  return typeof packet.node_id === 'string'
    && packet.node_id.length > 0
    && typeof packet.timestamp === 'string'
    && Number.isFinite(Date.parse(packet.timestamp))
    && (packet.status === 'healthy' || packet.status === 'possible_leak' || packet.status === 'confirmed_leak')
    && typeof packet.confidence === 'number'
    && Number.isFinite(packet.confidence)
    && packet.confidence >= 0 && packet.confidence <= 100
    && typeof packet.battery === 'number'
    && Number.isFinite(packet.battery)
    && packet.battery >= 0 && packet.battery <= 100;
}

function parsePackets(payload: unknown): SensorPacket[] {
  if (!Array.isArray(payload) || !payload.every(isSensorPacket)) {
    throw new Error('Sensor source must return an array of packets with node_id, timestamp, status, confidence, and battery.');
  }
  return payload;
}

function rememberPackets(packets: SensorPacket[]): SensorNode[] {
  latestPackets = packets.map((packet) => ({ ...packet }));
  for (const packet of latestPackets) {
    const previous = historyByNode.get(packet.node_id) ?? [];
    const existingIndex = previous.findIndex((item) => item.timestamp === packet.timestamp);
    const next = existingIndex === -1
      ? [...previous, packet]
      : previous.map((item, index) => index === existingIndex ? packet : item);
    historyByNode.set(packet.node_id, next.slice(-HISTORY_SIZE));
  }
  return latestPackets.map((current) => ({
    current: { ...current },
    history: (historyByNode.get(current.node_id) ?? [current]).map((packet) => ({ ...packet })),
  }));
}

/** Fetch with timeout wrapper for ISSUE 12: No Error Recovery */
async function fetchWithTimeout(url: string, options: RequestInit = {}, timeout: number = FETCH_TIMEOUT_MS): Promise<Response> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeout);

  try {
    const response = await fetch(url, {
      ...options,
      signal: controller.signal
    });
    clearTimeout(timeoutId);
    return response;
  } catch (error) {
    clearTimeout(timeoutId);
    throw error;
  }
}

/** Retry wrapper for API calls */
async function fetchWithRetry<T>(
  fetchFn: () => Promise<T>,
  maxRetries: number = MAX_RETRIES,
  delay: number = RETRY_DELAY_MS
): Promise<T> {
  let lastError: Error | undefined;

  for (let attempt = 0; attempt < maxRetries; attempt++) {
    try {
      return await fetchFn();
    } catch (error) {
      lastError = error instanceof Error ? error : new Error(String(error));

      // Don't retry on abort signal (navigation/cancel)
      if (lastError.name === 'AbortError') {
        throw lastError;
      }

      // Log retry attempt
      console.warn(`Fetch attempt ${attempt + 1}/${maxRetries} failed:`, lastError.message);

      // Wait before retry (except on last attempt)
      if (attempt < maxRetries - 1) {
        await new Promise(resolve => setTimeout(resolve, delay * Math.pow(2, attempt)));
      }
    }
  }

  throw lastError;
}

let pollCount = 0;

/** Realistic in-memory provider; the status mix is fixed so all alert tiers stay visible. */
export const mockSensorDataSource: SensorDataProvider = {
  async getNodes() {
    await Promise.resolve();
    const timestamp = new Date().toISOString();
    pollCount += 1;
    const packets = latestPackets.map((packet, index) => {
      const confidenceNudge = pollCount % 3 === 0 ? 1 : pollCount % 3 === 1 ? -1 : 0;
      return {
        ...packet,
        timestamp,
        confidence: Math.min(100, Math.max(0, packet.confidence + confidenceNudge)),
        battery: Math.max(0, Math.round((packet.battery - (index === 0 ? 0.015 : 0.003)) * 100) / 100),
      };
    });
    return rememberPackets(packets);
  },
};

/**
 * Ready-to-wire local JSON provider with error recovery and retry handling.
 * ISSUE 12: Added retry/timeout handling for API calls
 */
export const localJsonSensorDataSource: SensorDataProvider = {
  async getNodes() {
    return fetchWithRetry(async () => {
      const response = await fetchWithTimeout('/api/sensors', {
        method: 'GET',
        headers: {
          'Accept': 'application/json',
          'Content-Type': 'application/json'
        }
      });

      if (!response.ok) {
        const errorText = await response.text().catch(() => 'no response body');
        throw new Error(`Sensor API returned HTTP ${response.status}: ${errorText}`);
      }

      const data = await response.json();
      return rememberPackets(parsePackets(data));
    });
  },
};

// Using mock data for initial testing
export const sensorDataSource = localJsonSensorDataSource;
