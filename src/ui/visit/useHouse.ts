/** La maison d'un bien en 3D : on la charge, on la meuble, et ce qu'elle raconte devient un état React. */
import { useEffect, useRef, useState, type RefObject } from 'react';
import { loadLayout, loadPlan } from '../../data';
import { emptyLayout } from '../../layout/publish';
import { decodeShare, type ShareResult } from '../../layout/share';
import { HouseViewer, type NavMode, type Touched } from '../../three/HouseViewer';
import type { AppData, Layout, PlanData, Property } from '../../types';

/** `adopted` : la maison reçue a pris la place de celle d'origine. Faux si elle est à l'essai, ou si le visiteur avait déjà la même. */
export type Opened = ShareResult & { adopted: boolean };

export interface HouseEvents {
  onFurniture: (uid: string | null) => void;
  onSurface: (surface: Touched | null) => void;
  /** Ce qu'a donné le lien partagé, s'il y en avait un dans l'adresse. */
  onShared: (result: Opened, viewer: HouseViewer) => void;
}

export interface House {
  /** null tant que la maison n'est pas chargée. */
  viewer: HouseViewer | null;
  plan: PlanData | null;
  /** La maison et ses meubles sont prêts à être montrés. */
  ready: boolean;
  error: string | null;
  /** Compte les changements de l'aménagement : l'interface relit alors `viewer.layout`. */
  revision: number;
  mode: NavMode;
  /** Étage et pièce du visiteur pendant la visite à pied. */
  level: number | null;
  room: string | null;
  /** Porte à portée de main. */
  door: { open: boolean } | null;
}

const CLOSED: House = { viewer: null, plan: null, ready: false, error: null, revision: 0, mode: 'orbit', level: null, room: null, door: null };
const NO_WEBGL = 'Ce navigateur ne peut pas afficher la 3D. Essayez avec une version récente de Chrome, Safari ou Firefox.';
const NO_HOUSE = 'La maison n’a pas pu être chargée. Vérifiez votre connexion, puis rechargez la page.';
/** On n'attend pas les meubles plus longtemps que ça : ils arrivent ensuite, un par un (ms). */
const PATIENCE = 6000;

/** Lieu par défaut du soleil, si le bien n'en donne pas : Troyes, nord en haut du plan. */
export const DEFAULT_SITE = { lat: 48.3, lon: 4.07, northDeg: 0 };

const wait = (ms: number) => new Promise<void>((done) => { window.setTimeout(done, ms); });

/** Ouvre l'aménagement d'un lien partagé. Il remplace celui du visiteur s'il n'avait rien changé ; sinon il reste à l'essai. */
async function openShared({ layout: mine }: HouseViewer, code: string, layout: Layout, plan: PlanData | null, data: AppData): Promise<Opened> {
  const result = await decodeShare(code, {
    catalog: data.furniture, plan, layout, styles: data.presets.furnitureStyles, ambiances: data.presets.ambiances, materials: data.materials.materials,
  });
  if (!result.ok || !mine) return { ...result, adopted: false };
  const before = mine.state;
  await mine.importState(result.state, { persist: mine.untouched });
  return { ...result, adopted: !mine.isDraft && mine.state !== before };
}

/** `share` : code d'aménagement lu dans l'adresse. */
export function useHouse(mount: RefObject<HTMLElement | null>, data: AppData, property: Property, share: string | null, events: HouseEvents): House {
  const [house, setHouse] = useState(CLOSED);
  const latest = useRef(events);
  useEffect(() => { latest.current = events; });

  useEffect(() => {
    const box = mount.current;
    if (!box) return;
    const patch = (next: Partial<House>) => setHouse((h) => ({ ...h, ...next }));
    let viewer: HouseViewer;
    try {
      viewer = new HouseViewer(box, {
        onSelectFurniture: (uid) => latest.current.onFurniture(uid),
        onSelectSurface: (surface) => latest.current.onSurface(surface),
        onLayoutChange: () => setHouse((h) => ({ ...h, revision: h.revision + 1 })),
        onModeChange: (mode) => patch({ mode }),
        onRoomChange: (level, room) => patch({ level, room }),
        onDoorNear: (door) => patch({ door }),
      });
    } catch (e) {
      console.error('WebGL indisponible.', e);
      patch({ error: NO_WEBGL });
      return;
    }
    // Pour les tests et le débogage : tout le viewer se pilote depuis la console.
    Object.assign(window, { __viewer: viewer });
    let closed = false;

    const open = async () => {
      const [plan, saved] = await Promise.all([loadPlan(property.id), loadLayout(property.id)]);
      const layout = saved ?? (plan && emptyLayout(property.id));
      if (closed) return;
      await viewer.load(property, data, plan);
      if (closed) return;
      patch({ viewer, plan });
      if (layout) {
        const furnished = viewer.loadLayout(layout).then(() => (share && !closed ? openShared(viewer, share, layout, plan, data) : null));
        furnished.then((result) => { if (result && !closed) latest.current.onShared(result, viewer); })
          .catch((e: unknown) => console.error('Aménagement illisible.', e));
        await Promise.race([furnished.catch(() => null), wait(PATIENCE)]);
      }
      if (closed) return;
      await viewer.warmUp();
      if (!closed) patch({ ready: true });
    };
    open().catch((e: unknown) => {
      if (closed) return;
      console.error('Maison indisponible.', e);
      patch({ error: NO_HOUSE });
    });

    return () => {
      closed = true;
      viewer.dispose();
      Object.assign(window, { __viewer: null });
      setHouse(CLOSED);
    };
  }, [mount, data, property, share]);

  return house;
}
