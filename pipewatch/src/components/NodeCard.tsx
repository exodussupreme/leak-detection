import {
  AlertOctagon,
  Battery,
  BatteryLow,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  CircleAlert,
  Clock3,
  TrendingUp,
} from 'lucide-react';
import type { LeakStatus, SensorNode, SensorPacket } from '../data/sensorData';
import type { DashboardCopy, Language } from '../i18n/translations';
import { localeForLanguage } from '../i18n/translations';

interface Props {
  node: SensorNode;
  pointNumber: number;
  position: 'inlet' | 'inLine' | 'outlet';
  language: Language;
  strings: DashboardCopy;
  expanded: boolean;
  onToggle: () => void;
}

function statusLabel(status: LeakStatus, strings: DashboardCopy) {
  if (status === 'confirmed_leak') return strings.statusConfirmed;
  if (status === 'possible_leak') return strings.statusPossible;
  return strings.statusHealthy;
}

function statusDetail(status: LeakStatus, strings: DashboardCopy) {
  if (status === 'confirmed_leak') return strings.confirmedMessage;
  if (status === 'possible_leak') return strings.possibleMessage;
  return strings.healthyMessage;
}

function BatteryDetails({ value, language, strings }: { value: number; language: Language; strings: DashboardCopy }) {
  const level = value <= 25 ? 'low' : value <= 45 ? 'watch' : 'good';
  const Icon = level === 'low' ? BatteryLow : Battery;
  const caption = level === 'low' ? strings.batteryLow : level === 'watch' ? strings.batteryWatch : strings.batteryGood;
  const number = new Intl.NumberFormat(localeForLanguage[language], { maximumFractionDigits: 0 }).format(Math.round(value));
  return (
    <div className={`technical-metric battery-detail battery-${level}`}>
      <span className="technical-label"><Icon size={18} />{strings.batteryHealth}</span>
      <strong className="technical-value">{number}%</strong>
      <div className="detail-battery-track" role="meter" aria-valuenow={Math.round(value)} aria-valuemin={0} aria-valuemax={100} aria-label={strings.batteryLevel}>
        <span style={{ width: `${Math.max(0, Math.min(100, value))}%` }} />
      </div>
      <span className="technical-hint">{caption}</span>
    </div>
  );
}

function plotPoints(history: SensorPacket[], key: 'confidence' | 'battery') {
  const left = 28;
  const right = 352;
  const top = 10;
  const bottom = 75;
  const span = Math.max(1, history.length - 1);
  return history.map((reading, index) => {
    const value = Math.max(0, Math.min(100, reading[key]));
    return `${left + (index / span) * (right - left)},${bottom - (value / 100) * (bottom - top)}`;
  }).join(' ');
}

function HistoryChart({ history, nodeId, language, strings }: {
  history: SensorPacket[];
  nodeId: string;
  language: Language;
  strings: DashboardCopy;
}) {
  const confidencePoints = plotPoints(history, 'confidence');
  const batteryPoints = plotPoints(history, 'battery');
  const latest = history[history.length - 1];
  const numeric = new Intl.NumberFormat(localeForLanguage[language]);
  const formatTime = (timestamp: string) => new Date(timestamp).toLocaleTimeString(localeForLanguage[language], { hour: 'numeric', minute: '2-digit' });
  return (
    <div className="history-panel">
      <div className="history-title-row"><span><TrendingUp size={17} />{strings.recentHistory}</span><span className="history-count">{strings.readingsCount.replace('{count}', numeric.format(history.length))}</span></div>
      <svg className="history-chart" viewBox="0 0 360 98" role="img" aria-label={`${nodeId}: ${strings.confidenceSeries} and ${strings.batterySeries}`}>
        <line x1="28" y1="10" x2="352" y2="10" className="chart-grid" />
        <line x1="28" y1="42.5" x2="352" y2="42.5" className="chart-grid" />
        <line x1="28" y1="75" x2="352" y2="75" className="chart-grid" />
        <text x="0" y="13" className="chart-axis">{numeric.format(100)}</text>
        <text x="8" y="45.5" className="chart-axis">{numeric.format(50)}</text>
        <text x="15" y="78" className="chart-axis">{numeric.format(0)}</text>
        <polyline points={batteryPoints} className="chart-line chart-battery" />
        <polyline points={confidencePoints} className="chart-line chart-confidence" />
        {history.map((reading, index) => {
          const x = 28 + (index / Math.max(1, history.length - 1)) * 324;
          const y = 75 - (Math.max(0, Math.min(100, reading.confidence)) / 100) * 65;
          return <circle key={`${reading.timestamp}-${index}`} cx={x} cy={y} r="2.5" className="chart-point"><title>{formatTime(reading.timestamp)}: {numeric.format(Math.round(reading.confidence))}%</title></circle>;
        })}
        <text x="28" y="94" className="chart-axis">{strings.earlier}</text>
        <text x="352" y="94" textAnchor="end" className="chart-axis">{strings.now}</text>
      </svg>
      <div className="chart-legend">
        <span><i className="legend-line confidence-line" />{strings.confidenceSeries}<strong>{numeric.format(Math.round(latest?.confidence ?? 0))}%</strong></span>
        <span><i className="legend-line battery-line" />{strings.batterySeries}<strong>{numeric.format(Math.round(latest?.battery ?? 0))}%</strong></span>
      </div>
    </div>
  );
}

export function NodeCard({ node, pointNumber, position, language, strings, expanded, onToggle }: Props) {
  const current = node.current;
  const status = current.status;
  const Icon = status === 'healthy' ? CheckCircle2 : status === 'possible_leak' ? CircleAlert : AlertOctagon;
  const locale = localeForLanguage[language];
  const formattedPoint = new Intl.NumberFormat(locale).format(pointNumber);
  const pointName = strings.pointLabel.replace('{number}', formattedPoint);
  const confidence = new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }).format(Math.round(current.confidence));
  const packetTime = new Date(current.timestamp).toLocaleString(locale, { dateStyle: 'medium', timeStyle: 'short' });
  const batteryIsLow = current.battery <= 25;

  return (
    <article className={`node-card node-${status}`} aria-labelledby={`node-title-${current.node_id}`}>
      <div className="node-card-topline">
        <div className="node-card-title"><span className="node-index">{formattedPoint}</span><h3 id={`node-title-${current.node_id}`}>{pointName}</h3></div>
        <span className={`node-status status-${status}`}><Icon size={21} strokeWidth={2.25} />{statusLabel(status, strings)}</span>
      </div>
      {batteryIsLow && <p className="node-battery-warning"><BatteryLow size={19} />{strings.lowBatteryShort}</p>}
      {!batteryIsLow && <p className="node-status-description">{statusDetail(status, strings)}</p>}
      <button
        className="details-toggle"
        type="button"
        aria-expanded={expanded}
        aria-controls={`details-${current.node_id}`}
        onClick={onToggle}
      >
        <span>{expanded ? strings.hideDetails : strings.details}</span>
        {expanded ? <ChevronUp size={19} /> : <ChevronDown size={19} />}
      </button>
      {expanded && (
        <section className="technical-details" id={`details-${current.node_id}`} aria-label={strings.detailsFor.replace('{point}', pointName)}>
          <h4>{strings.technicalDetails}</h4>
          <dl className="detail-metadata">
            <div><dt>{strings.sensorId}</dt><dd>{current.node_id}</dd></div>
            <div><dt>{strings.position}</dt><dd>{strings[position]}</dd></div>
            <div><dt>{strings.lastPacket}</dt><dd><Clock3 size={14} />{packetTime}</dd></div>
          </dl>
          <div className="technical-metrics">
            <div className="technical-metric">
              <span className="technical-label"><Icon size={18} />{strings.signalConfidence}</span>
              <strong className="technical-value">{confidence}%</strong>
              <span className="technical-hint">{statusLabel(status, strings)}</span>
            </div>
            <BatteryDetails value={current.battery} language={language} strings={strings} />
          </div>
          <HistoryChart history={node.history} nodeId={current.node_id} language={language} strings={strings} />
        </section>
      )}
    </article>
  );
}
