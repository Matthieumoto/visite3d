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
