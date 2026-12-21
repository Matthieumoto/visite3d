/** Onglet Couleurs : relie le nuancier et les matières à ce que montre la maison, pièce par pièce. */
import type { HouseViewer } from '../../three/HouseViewer';
import type { AppData, MaterialDef, Property, SurfaceFinish } from '../../types';
import { ColorTab, type SurfaceValue } from './ColorTab';
import type { Say } from './Message';
import { ALL_ROOMS, materialsFor, parsePlace, placeGroups, roomsIn, type Place, type Side } from './places';

export interface Painting {
  /** Identifiant de l'endroit choisi (voir places.ts). */
  place: string;
  side: Side;
}

interface Props {
  viewer: HouseViewer;
  data: AppData;
  property: Property;
  painting: Painting;
  /** `show` : le visiteur a choisi l'endroit dans la liste, il faut le lui montrer. */
  onPainting: (painting: Painting, show?: Place) => void;
  say: Say;
}

/** Matières unies ou imprimées : elles gardent la teinte choisie quand on passe de l'une à l'autre. */
const TAKES_TINT = new Set(['Peintures', 'Papiers peints']);

function keptColor(next: MaterialDef, before: MaterialDef | undefined, color: string): string {
  return before && TAKES_TINT.has(before.family) && TAKES_TINT.has(next.family) ? color : next.color;
}

export function PaintTab({ viewer, data, property, painting, onPainting, say }: Props) {
  const place = parsePlace(painting.place, property) ?? { kind: 'all' as const };
  const { side } = painting;
  const { layout } = viewer;
  const rooms = roomsIn(place, property);
  const materials = materialsFor(place, side, data.materials.materials);
  const strips = data.materials.wallPalettes;

  // Pour toutes les pièces, on montre la première : c'est aussi la plus grande.
  const finish = place.kind === 'house'
    ? viewer.surfaceOf({ target: place.target, room: null, level: 0 })
    : viewer.surfaceOf({ target: side, room: rooms[0]?.id ?? null, level: rooms[0]?.level ?? 0 });
  const current = materials.find((m) => m.id === finish?.materialId);
  const value: SurfaceValue = { materialId: finish?.materialId ?? null, color: finish?.color ?? current?.color ?? '#ffffff' };

  const finishOf = ({ materialId, color }: SurfaceValue): SurfaceFinish => {
    const material = materials.find((m) => m.id === materialId) ?? materials[0]!;
    return material.fixedColor ? { materialId: material.id } : { materialId: material.id, color };
  };
  const change = (next: SurfaceValue, live: boolean) => {
    const material = materials.find((m) => m.id === next.materialId);
    const swapped = material && next.materialId !== value.materialId;
    const paint = finishOf(swapped ? { ...next, color: keptColor(material, current, value.color) } : next);
    if (!layout) viewer.setMaterial(place.kind === 'house' ? place.target : side, paint.materialId, paint.color);
    else if (place.kind === 'house') layout.setHouseFinish(place.target, paint, { live });
    else layout.setFinishes(rooms.map((r) => r.id), { [side]: paint }, { live });
  };

  const everywhere = () => {
    layout?.setFinishes(roomsIn({ kind: 'all' }, property).map((r) => r.id), { [side]: finishOf(value) });
    say({ text: side === 'wall' ? 'Tous les murs ont la même peinture.' : 'Le même sol partout.', actions: [{ label: 'Annuler', run: () => layout?.undo() }] });
  };
  const state = layout?.state;
  const changed = place.kind === 'house' ? !!state?.house?.[place.target] : rooms.some((r) => state?.finishes[r.id]?.[side]);
  const reset = () => {
    if (place.kind === 'house') layout?.setHouseFinish(place.target, null);
    else layout?.setFinishes(rooms.map((r) => r.id), { [side]: undefined });
  };

  return (
    <ColorTab
      groups={placeGroups(property)}
      place={place.kind === 'all' ? ALL_ROOMS : painting.place}
      onPlace={(id) => onPainting({ ...painting, place: id }, parsePlace(id, property) ?? undefined)}
      side={place.kind === 'house' ? null : side}
      onSide={(next) => onPainting({ ...painting, side: next })}
      materials={materials}
      value={value}
      strips={strips}
      onChange={change}
      onEverywhere={layout && place.kind === 'room' ? everywhere : undefined}
      onReset={changed ? reset : undefined}
    />
  );
}
