import { AlertOctagon, ArrowRight, CheckCircle2, CircleAlert } from 'lucide-react';
import type { LeakStatus, SensorNode } from '../data/sensorData';
import type { DashboardCopy, Language } from '../i18n/translations';
import { localeForLanguage } from '../i18n/translations';

interface Props {
  nodes: SensorNode[];
  strings: DashboardCopy;
  language: Language;
}

function labelFor(status: LeakStatus, strings: DashboardCopy) {
  if (status === 'confirmed_leak') return strings.statusConfirmed;
  if (status === 'possible_leak') return strings.statusPossible;
  return strings.statusHealthy;
}

export function PipelineSequence({ nodes, strings, language }: Props) {
  const locale = localeForLanguage[language];
  return (
    <div className="pipeline-route" role="group" aria-label={strings.routeDescription}>
      <span className="route-track" aria-hidden="true" />
      {nodes.map((node, index) => {
        const status = node.current.status;
        const Icon = status === 'healthy' ? CheckCircle2 : status === 'possible_leak' ? CircleAlert : AlertOctagon;
        const point = new Intl.NumberFormat(locale).format(index + 1);
        return (
          <div className={`route-point route-${status}`} key={node.current.node_id}>
            <span className="route-marker"><Icon size={27} strokeWidth={2.25} /></span>
            <strong className="route-point-name">{strings.pointLabel.replace('{number}', point)}</strong>
            <span className={`route-point-status route-status-${status}`}>{labelFor(status, strings)}</span>
            {index < nodes.length - 1 && <ArrowRight className="route-arrow" size={21} aria-hidden="true" />}
          </div>
        );
      })}
    </div>
  );
}
