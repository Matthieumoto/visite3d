/** Le réseau est lent : où en est l'arrivée des meubles. */
interface Props {
  /** Part de ceux qui sont là (0 à 1). */
  share: number;
}

export function Progress({ share }: Props) {
  return (
    <div className="avance" role="progressbar" aria-label="Les meubles arrivent" aria-valuenow={Math.round(share * 100)}>
      <i style={{ transform: `scaleX(${share})` }} />
    </div>
  );
}

/** La maison est déjà ouverte : on peut se promener pendant que le reste arrive. */
export function Arriving({ share }: Props) {
  return (
    <div className="emmenage">
      <p>On emménage…</p>
      <Progress share={share} />
    </div>
  );
}
