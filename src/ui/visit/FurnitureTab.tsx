/** Onglet Meubles : le catalogue, et la fiche du meuble que l'on modifie. */
import type { FurnitureManager } from '../../three/FurnitureManager';
import type { PlacedItem } from '../../three/furniture/types';
import { canRecolour } from '../../layout/catalog';
import { roomKindOf } from '../../layout/rooms';
import type { AppData, FurnitureDef, PlanData, RoomInfo } from '../../types';
import { Toggle } from '../controls';
import { Icon } from '../icons';
import { Catalogue, type ScreenPoint } from './Catalogue';
import { Inspector } from './Inspector';
import type { Say } from './notes';
import type { Direction } from './nudge';
import { RoomItems } from './RoomItems';

interface Props {
  layout: FurnitureManager;
  data: AppData;
  plan: PlanData | null;
  /** Meuble dont on montre la fiche. */
  edited: string | null;
  /** Pièce que l'on regarde. */
  room: RoomInfo | null;
  /** Les meubles sont affichés dans la maison. */
  furnished: boolean;
  onFurnished: (on: boolean) => void;
  onAdd: (def: FurnitureDef, point?: ScreenPoint) => void;
  /** Un objet choisi dans la liste. */
  onPick: (uid: string) => void;
  onPush: (direction: Direction) => void;
  onBack: () => void;
  say: Say;
}

export function FurnitureTab({ layout, data, plan, edited, room, furnished, onFurnished, onAdd, onPick, onPush, onBack, say }: Props) {
  const placed = edited ? layout.get(edited) : null;
  const kind = room && roomKindOf(room);
  const removed = layout.removedItems();
  const { overrides, added, emptied } = layout.state;
  const changed = emptied || added.length > 0 || Object.keys(overrides).length > 0;
  const undo = { label: 'Annuler', run: () => { layout.undo(); } };
  const undoable = (text: string, run: () => Promise<void>) => {
    void run();
    say({ text, actions: [undo] });
  };
  const putBack = async () => {
    const before = layout.removedItems().length;
    await layout.setEmptied(false);
    const left = layout.removedItems().length - before;
    if (left > 1) say({ text: `${left} meubles n’avaient plus la place : ils sont dans « Meubles retirés ».`, actions: [undo] });
    if (left === 1) say({ text: 'Un meuble n’avait plus la place : il est dans « Meubles retirés ».', actions: [undo] });
  };
  return (
    <>
      {placed && <Sheet key={placed.uid} placed={placed} layout={layout} data={data} onPush={onPush} onBack={onBack} say={say} />}
      <Catalogue
        items={data.furniture.items} room={room && kind ? { name: room.name, kind } : null} onAdd={onAdd} hidden={!!placed}
        present={<RoomItems key={room?.id ?? ''} layout={layout} plan={plan} room={room} onPick={onPick} />}
      >
        {removed.length > 0 && !emptied && (
          <>
            <h3>Meubles retirés</h3>
            <ul className="retires">
              {removed.map(({ uid, label }) => (
                <li key={uid}><button onClick={() => void layout.restore(uid)}><span>{label}<span className="sr-only"> : remettre</span></span><Icon name="plus" size={20} /></button></li>
              ))}
            </ul>
          </>
        )}
        <div className="pied-volet">
          <Toggle label="Montrer les meubles" checked={furnished} onChange={onFurnished} />
          {emptied
            ? <button className="btn ligne" onClick={() => void putBack()}>Remettre les meubles</button>
            : <button className="btn ligne" onClick={() => undoable('La maison est vide. Les équipements fixés au mur restent.', () => layout.setEmptied(true))}>Partir d’une maison vide</button>}
          {changed && (
            <button className="btn ligne" onClick={() => undoable('Les meubles sont revenus à leur place.', () => layout.refurnish())}>
              <Icon name="reset" size={20} />Remeubler comme au départ
            </button>
          )}
        </div>
      </Catalogue>
    </>
  );
}

function Sheet({ placed: { uid, def, variant, origin }, layout, data, onPush, onBack, say }: { placed: PlacedItem } & Pick<Props, 'layout' | 'data' | 'onPush' | 'onBack' | 'say'>) {
  /** Un coloris du modèle se désigne par son nom : certains meubles n'acceptent pas d'autre couleur. */
  const choiceOf = (hex: string) => def.variants.find((v) => v.color.toLowerCase() === hex.toLowerCase())?.id ?? hex;
  const replace = async (next: FurnitureDef) => {
    if (!(await layout.replace(uid, next.id)) && layout.refusal) say(layout.refusal);
  };
  return (
    <Inspector
      def={def}
      color={canRecolour(def) ? variant?.color ?? null : null}
      strips={data.materials.wallPalettes}
      alternatives={layout.alternatives(uid)}
      notes={layout.issues(uid).map((i) => i.message)}
      onColor={(hex, live) => layout.setVariant(uid, choiceOf(hex), { live })}
      onPush={onPush}
      onReplace={(next) => void replace(next)}
      onReset={origin === 'layout' && layout.state.overrides[uid] ? () => void layout.reset(uid) : undefined}
      onBack={onBack}
    />
  );
}
