/** Gestes sur le meuble choisi, juste au-dessus de la vue. */
import { Icon, type IconName } from '../icons';

interface Props {
  name: string;
  onRotate: (degrees: number) => void;
  onDuplicate: () => void;
  onRemove: () => void;
  onEdit: () => void;
  onClose: () => void;
}

export function ItemBar({ name, onRotate, onDuplicate, onRemove, onEdit, onClose }: Props) {
  const actions: { icon: IconName; label: string; run: () => void; danger?: boolean }[] = [
    { icon: 'rotateLeft', label: 'Tourner à gauche', run: () => onRotate(45) },
    { icon: 'rotateRight', label: 'Tourner à droite', run: () => onRotate(-45) },
    { icon: 'copy', label: 'Dupliquer', run: onDuplicate },
    { icon: 'roller', label: 'Couleur et modèle', run: onEdit },
    { icon: 'trash', label: 'Retirer', run: onRemove, danger: true },
  ];
  return (
    <div className="barre-meuble" role="toolbar" aria-label={`Meuble choisi : ${name}`}>
      <strong>{name}</strong>
      {actions.map((a) => (
        <button key={a.icon} className={`rond${a.danger ? ' danger' : ''}`} onClick={a.run} aria-label={a.label} title={a.label}><Icon name={a.icon} /></button>
      ))}
      <button className="rond" onClick={onClose} aria-label="Ne plus choisir ce meuble" title="Fermer"><Icon name="close" /></button>
    </div>
  );
}
