import { useCallback, useEffect, useState, type FormEvent } from 'react';
import {
  ArrowRight,
  BatteryLow,
  CheckCircle2,
  CircleAlert,
  Languages,
  RotateCcw,
  RefreshCw,
  ShieldCheck,
  Waves,
  XOctagon,
} from 'lucide-react';
import { NodeCard } from './components/NodeCard';
import { PipelineSequence } from './components/PipelineSequence';
import { sensorDataSource, type LeakStatus, type SensorNode } from './data/sensorData';
import { copy, languageOptions, localeForLanguage, type DashboardCopy, type Language } from './i18n/translations';

const POLL_INTERVAL_MS = 5_000;
const MOCK_OTP = '123456';
type Screen = 'welcome' | 'phone' | 'otp' | 'dashboard';

function template(text: string, values: Record<string, string | number> = {}) {
  return Object.entries(values).reduce((result, [key, value]) => result.split(`{${key}}`).join(String(value)), text);
}

function getInitialLanguage(): Language {
  try {
    const stored = window.localStorage.getItem('field-flow-language');
    if (stored === 'ta' || stored === 'hi' || stored === 'en') return stored;
  } catch { /* Private browsing can block local storage; English remains available. */ }
  return 'en';
}

function Brand({ strings }: { strings: DashboardCopy }) {
  return (
    <span className="brand-lockup">
      <span className="brand-mark" aria-hidden="true"><Waves size={23} strokeWidth={2.2} /></span>
      <span className="brand-wordmark"><span>FIELD</span><span>FLOW</span></span>
      <span className="brand-description">{strings.irrigationMonitor}</span>
    </span>
  );
}

function LanguagePicker({ language, onChange, strings }: {
  language: Language;
  onChange: (language: Language) => void;
  strings: DashboardCopy;
}) {
  return (
    <label className="language-picker">
      <Languages size={20} aria-hidden="true" />
      <span className="visually-hidden">{strings.chooseLanguage}</span>
      <select aria-label={strings.chooseLanguage} value={language} onChange={(event) => onChange(event.target.value as Language)}>
        {languageOptions.map((option) => <option value={option.code} key={option.code}>{option.label}</option>)}
      </select>
    </label>
  );
}

function formatTime(timestamp: string, language: Language) {
  return new Intl.DateTimeFormat(localeForLanguage[language], { hour: 'numeric', minute: '2-digit' }).format(new Date(timestamp));
}

function statusCopy(status: LeakStatus, strings: DashboardCopy) {
  if (status === 'confirmed_leak') return strings.statusConfirmed;
  if (status === 'possible_leak') return strings.statusPossible;
  return strings.statusHealthy;
}

function App() {
  const [language, setLanguage] = useState<Language>(getInitialLanguage);
  const strings = copy[language];
  const locale = localeForLanguage[language];
  const [screen, setScreen] = useState<Screen>('welcome');
  const [phone, setPhone] = useState('');
  const [otp, setOtp] = useState('');
  const [formError, setFormError] = useState('');
  const [nodes, setNodes] = useState<SensorNode[]>([]);
  const [refreshedAt, setRefreshedAt] = useState(new Date().toISOString());
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [expandedNodes, setExpandedNodes] = useState<Set<string>>(() => new Set());

  useEffect(() => {
    document.documentElement.lang = locale;
    document.title = `${strings.brand} · ${strings.dashboardTitle}`;
    try { window.localStorage.setItem('field-flow-language', language); } catch { /* Optional preference only. */ }
  }, [language, locale, strings.brand, strings.dashboardTitle]);

  const refresh = useCallback(async (showSpinner = false) => {
    if (showSpinner) setIsRefreshing(true);
    try {
      const next = await sensorDataSource.getNodes();
      setNodes(next);
      setRefreshedAt(new Date().toISOString());
    } catch (error) {
      console.error('Unable to refresh sensor readings', error);
    } finally {
      if (showSpinner) setIsRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
    const timer = window.setInterval(() => void refresh(), POLL_INTERVAL_MS);
    return () => window.clearInterval(timer);
  }, [refresh]);

  const setPreferredLanguage = (nextLanguage: Language) => setLanguage(nextLanguage);
  const handlePhoneSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (phone.replace(/\D/g, '').length !== 10) {
      setFormError(strings.phoneError);
      return;
    }
    setFormError('');
    setScreen('otp');
  };
  const handleOtpSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (otp !== MOCK_OTP) {
      setFormError(strings.codeError);
      return;
    }
    setFormError('');
    setExpandedNodes(new Set());
    setScreen('dashboard');
  };
  const startOver = () => {
    setScreen('welcome');
    setPhone('');
    setOtp('');
    setFormError('');
    setExpandedNodes(new Set());
  };

  if (screen === 'welcome') {
    return (
      <main className="entry-page">
        <header className="entry-header"><Brand strings={strings} /><LanguagePicker language={language} onChange={setPreferredLanguage} strings={strings} /></header>
        <section className="welcome-layout" aria-labelledby="welcome-title">
          <div className="welcome-copy">
            <span className="welcome-eyebrow"><span className="eyebrow-dot" />{strings.welcomeEyebrow}</span>
            <h1 id="welcome-title">{strings.welcomeTitle}</h1>
            <p>{strings.welcomeText}</p>
            <button className="primary-button welcome-button" onClick={() => setScreen('phone')}>
              {strings.getStarted}<ArrowRight size={21} />
            </button>
            <div className="welcome-footnote"><ShieldCheck size={17} /><span>{strings.welcomeNote}</span></div>
          </div>
          <div className="welcome-illustration" aria-hidden="true">
            <div className="illustration-sun" />
            <div className="field-line field-line-one" />
            <div className="field-line field-line-two" />
            <div className="field-pipe"><span /><span /><span /></div>
            <div className="illustration-point illustration-point-one"><CheckCircle2 size={28} /></div>
            <div className="illustration-point illustration-point-two"><CircleAlert size={28} /></div>
            <div className="illustration-point illustration-point-three"><CheckCircle2 size={28} /></div>
            <span className="illustration-drop drop-one" />
            <span className="illustration-drop drop-two" />
            <div className="illustration-caption"><Waves size={18} /><span>FIELD FLOW <small>·</small> WATER CHECK</span></div>
          </div>
        </section>
      </main>
    );
  }

  if (screen === 'phone' || screen === 'otp') {
    return (
      <main className="entry-page login-page">
        <header className="entry-header">
          <button className="brand-button" onClick={startOver} aria-label={strings.brandHome}><Brand strings={strings} /></button>
          <LanguagePicker language={language} onChange={setPreferredLanguage} strings={strings} />
        </header>
        <section className="login-layout" aria-labelledby="login-title">
          <div className="login-art" aria-hidden="true"><span className="login-art-circle"><Waves size={53} /></span><span className="login-art-drop"><ShieldCheck size={26} /></span></div>
          <form className="login-card" onSubmit={screen === 'phone' ? handlePhoneSubmit : handleOtpSubmit}>
            <span className="login-step-label">{screen === 'phone' ? '01 / 02' : '02 / 02'}</span>
            <h1 id="login-title">{screen === 'phone' ? strings.phoneTitle : strings.codeTitle}</h1>
            <p className="login-description">{screen === 'phone' ? strings.phoneText : strings.codeText}</p>
            {screen === 'phone' ? (
              <>
                <label className="field-label" htmlFor="phone-number">{strings.phoneLabel}</label>
                <div className="input-wrap phone-input-wrap"><span className="country-prefix">+91</span><input id="phone-number" type="tel" inputMode="numeric" autoComplete="tel-national" placeholder={strings.phonePlaceholder} maxLength={10} value={phone} onChange={(event) => { setPhone(event.target.value.replace(/\D/g, '').slice(0, 10)); setFormError(''); }} /></div>
                <p className="field-helper">{strings.phoneHelp}</p>
                {formError && <p className="form-error" role="alert">{formError}</p>}
                <button className="primary-button form-submit" type="submit">{strings.continue}<ArrowRight size={19} /></button>
              </>
            ) : (
              <>
                <label className="field-label" htmlFor="otp-code">{strings.codeLabel}</label>
                <input className="input-wrap otp-input" id="otp-code" type="text" inputMode="numeric" autoComplete="one-time-code" placeholder={strings.codePlaceholder} maxLength={6} value={otp} onChange={(event) => { setOtp(event.target.value.replace(/\D/g, '').slice(0, 6)); setFormError(''); }} />
                <div className="demo-code-note"><span>{strings.demoCode}</span><strong>123456</strong><small>{strings.codeHelp}</small></div>
                {formError && <p className="form-error" role="alert">{formError}</p>}
                <button className="primary-button form-submit" type="submit">{strings.verifyAndContinue}<ArrowRight size={19} /></button>
                <button className="text-button" type="button" onClick={() => { setScreen('phone'); setOtp(''); setFormError(''); }}>{strings.changePhone}</button>
              </>
            )}
          </form>
        </section>
      </main>
    );
  }

  const confirmedNode = nodes.find((node) => node.current.status === 'confirmed_leak');
  const possibleNode = nodes.find((node) => node.current.status === 'possible_leak');
  const primaryNode = confirmedNode ?? possibleNode ?? nodes[0];
  const overallStatus: LeakStatus = primaryNode?.current.status ?? 'healthy';
  const primaryIndex = primaryNode ? nodes.findIndex((node) => node.current.node_id === primaryNode.current.node_id) : 0;
  const pointText = template(strings.pointShort, { number: new Intl.NumberFormat(locale).format(primaryIndex + 1) });
  const healthyIcon = overallStatus === 'healthy';
  const overallTitle = overallStatus === 'confirmed_leak'
    ? template(strings.confirmedHeadline, { point: pointText })
    : overallStatus === 'possible_leak'
      ? template(strings.possibleHeadline, { point: pointText })
      : strings.healthyHeadline;
  const overallMessage = overallStatus === 'confirmed_leak'
    ? strings.confirmedMessage
    : overallStatus === 'possible_leak'
      ? strings.possibleMessage
      : strings.healthyMessage;
  const lowBattery = nodes.find((node) => node.current.battery <= 25);
  const lowBatteryIndex = lowBattery ? nodes.findIndex((node) => node.current.node_id === lowBattery.current.node_id) : -1;
  const lowBatteryPoint = lowBattery ? template(strings.pointLabel, { number: new Intl.NumberFormat(locale).format(lowBatteryIndex + 1) }) : '';

  return (
    <main className="dashboard-page">
      <header className="dashboard-header">
        <Brand strings={strings} />
        <div className="dashboard-header-actions">
          <span className="updated-label"><span className="updated-dot" />{strings.updated} {formatTime(refreshedAt, language)}</span>
          <LanguagePicker language={language} onChange={setPreferredLanguage} strings={strings} />
          <button className="icon-button refresh-action" onClick={() => void refresh(true)} disabled={isRefreshing} aria-label={strings.refresh} title={strings.refresh}>
            <RefreshCw size={20} className={isRefreshing ? 'spin' : ''} /><span>{strings.refresh}</span>
          </button>
          <button className="start-over-button" onClick={startOver} aria-label={strings.startAgain}><RotateCcw size={18} /><span>{strings.startAgain}</span></button>
        </div>
      </header>

      <div className="dashboard-content">
        <div className="dashboard-title-row">
          <div><p className="dashboard-overline">{strings.sectionName}</p><h1>{strings.dashboardTitle}</h1></div>
          <p className="polling-note"><span className="polling-dot" />{strings.automaticUpdates}</p>
        </div>

        {primaryNode ? (
          <section className={`overall-status overall-${overallStatus}`} aria-labelledby="overall-title" aria-live="polite">
            <span className="overall-status-label">{strings.overviewLabel}</span>
            <div className="overall-status-content">
              <span className="overall-status-icon" aria-hidden="true">
                {healthyIcon ? <CheckCircle2 size={51} strokeWidth={1.8} /> : overallStatus === 'possible_leak' ? <CircleAlert size={51} strokeWidth={1.8} /> : <XOctagon size={51} strokeWidth={1.8} />}
              </span>
              <div className="overall-copy"><h2 id="overall-title">{overallTitle}</h2><p>{overallMessage}</p></div>
            </div>
            <span className="overall-status-word">{statusCopy(overallStatus, strings)}</span>
          </section>
        ) : (
          <section className="overall-status overall-healthy" aria-live="polite"><div className="loading-status"><RefreshCw size={22} className="spin" />{strings.connecting}</div></section>
        )}

        {lowBattery && (
          <aside className="battery-notice" role="status">
            <BatteryLow size={22} aria-hidden="true" />
            <span>{template(strings.batteryWarning, { point: lowBatteryPoint })}</span>
          </aside>
        )}

        <section className="route-section" aria-labelledby="route-heading">
          <div className="section-heading"><span className="section-icon-small"><Waves size={19} /></span><div><h2 id="route-heading">{strings.routeHeading}</h2><p>{strings.routeHint}</p></div></div>
          <PipelineSequence nodes={nodes} strings={strings} language={language} />
        </section>

        <section className="node-section" aria-labelledby="nodes-heading">
          <div className="section-heading"><span className="section-icon-small"><ShieldCheck size={18} /></span><div><h2 id="nodes-heading">{strings.nodeHeading}</h2><p>{strings.nodeSubheading}</p></div></div>
          <div className="node-list">
            {nodes.map((node, index) => {
              const pointNumber = index + 1;
              const position = index === 0 ? 'inlet' : index === nodes.length - 1 ? 'outlet' : 'inLine';
              return (
                <NodeCard
                  key={node.current.node_id}
                  node={node}
                  pointNumber={pointNumber}
                  position={position}
                  language={language}
                  strings={strings}
                  expanded={expandedNodes.has(node.current.node_id)}
                  onToggle={() => setExpandedNodes((previous) => {
                    const next = new Set(previous);
                    if (next.has(node.current.node_id)) next.delete(node.current.node_id);
                    else next.add(node.current.node_id);
                    return next;
                  })}
                />
              );
            })}
          </div>
        </section>

        <footer className="dashboard-footer"><span className="footer-live-dot" />{strings.sampleData}<span className="footer-divider">·</span>{strings.automaticUpdates}</footer>
      </div>
    </main>
  );
}

export default App;
