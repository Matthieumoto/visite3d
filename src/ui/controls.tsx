import type { ReactNode } from 'react';
import { Icon, type IconName } from './icons';

/** Un choix parmi quelques-uns, tous visibles. */
export function Choice<T extends string>({ value, options, onChange, label }: {
  value: T;
  options: readonly { value: T; label: string; icon?: IconName }[];
  onChange: (value: T) => void;
  label: string;
}) {
  return (
    <div className="choix" role="radiogroup" aria-label={label}>
      {options.map((o) => (
        <button key={o.value} role="radio" aria-checked={o.value === value} onClick={() => onChange(o.value)}>
          {o.icon && <Icon name={o.icon} size={20} />}
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function Toggle({ checked, onChange, label }: { checked: boolean; onChange: (on: boolean) => void; label: string }) {
  return (
    <button className="bascule" role="switch" aria-checked={checked} onClick={() => onChange(!checked)}>
      {label}
      <i />
    </button>
  );
}

export function Segmented<T extends string>(props: {
  value: T;
  options: { value: T; label: string }[];
  onChange: (v: T) => void;
  label: string;
}) {
  return (
    <div className="segmented" role="radiogroup" aria-label={props.label}>
      {props.options.map((o) => (
        <button
          key={o.value}
          role="radio"
          aria-checked={o.value === props.value}
          className={o.value === props.value ? 'on' : ''}
          onClick={() => props.onChange(o.value)}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function Switch(props: { checked: boolean; onChange: (v: boolean) => void; label: string; disabled?: boolean }) {
  return (
    <label className={`switch-row${props.disabled ? ' disabled' : ''}`}>
      <span>{props.label}</span>
      <button
        role="switch"
        aria-checked={props.checked}
        aria-label={props.label}
        disabled={props.disabled}
        className={`switch${props.checked ? ' on' : ''}`}
        onClick={() => props.onChange(!props.checked)}
      >
        <i />
      </button>
    </label>
  );
}

export function Section(props: { title: string; children: ReactNode }) {
  return (
    <section className="panel-section">
      <h3>{props.title}</h3>
      {props.children}
    </section>
  );
}

export function Swatch(props: { color: string; label: string; selected?: boolean; onClick: () => void }) {
  return (
    <button
      className={`swatch${props.selected ? ' on' : ''}`}
      style={{ background: props.color }}
      title={props.label}
      aria-label={props.label}
      aria-pressed={!!props.selected}
      onClick={props.onClick}
    />
  );
}
