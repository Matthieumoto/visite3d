/** La maison d'un bien en 3D : on la charge, on la meuble, et ce qu'elle raconte devient un état React. */
import { useEffect, useRef, useState, type RefObject } from 'react';
import { loadLayout, loadPlan } from '../../data';
import { emptyLayout } from '../../layout/publish';
import { decodeShare, type ShareResult } from '../../layout/share';
import { wait } from '../../patience';
import type { FurnitureManager } from '../../three/FurnitureManager';
import { HouseViewer, type NavMode, type Touched } from '../../three/HouseViewer';
import type { AppData, PlanData, Property } from '../../types';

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
  /** La maison est prête à être montrée. */
  ready: boolean;
  /** Part des meubles déjà arrivés, quand le réseau est lent ; null s'il n'en manque pas. */
  arriving: number | null;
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

const CLOSED: House = { viewer: null, plan: null, ready: false, arriving: null, error: null, revision: 0, mode: 'orbit', level: null, room: null, door: null };
const NO_WEBGL = 'Ce navigateur ne peut pas afficher la 3D. Essayez avec une version récente de Chrome, Safari ou Firefox.';
const NO_HOUSE = 'La maison n’a pas pu être chargée. Vérifiez votre connexion, puis rechargez la page.';
/** Si tous les meubles sont là d'ici là, la maison se montre complète. Sinon, ceux que le visiteur a sous les yeux suffisent (ms). */
const PATIENCE = 2500;
/** Au-delà, on montre la maison telle qu'elle est : les meubles continuent d'arriver (ms). */
const LIMIT = 9000;

/** Lieu par défaut du soleil, si le bien n'en donne pas : Troyes, nord en haut du plan. */
export const DEFAULT_SITE = { lat: 48.3, lon: 4.07, northDeg: 0 };

interface Furnishing {
  /** Ce qu'il faut dire du lien reçu ; null s'il n'y en avait pas. */
  readonly opened: Opened | null;
  /** Tous les meubles sont là. Ne lève pas d'erreur : un aménagement abîmé n'empêche pas de visiter la maison. */
  readonly complete: Promise<void>;
}

const unreadable = (e: unknown): void => console.error('Aménagement illisible.', e);

/** Fait venir les meubles. Un aménagement reçu remplace celui du visiteur s'il n'avait rien changé ; sinon il reste à l'essai. */
function furnish(mine: FurnitureManager, received: ShareResult | null): Furnishing {
  if (!received?.ok) return { opened: received && { ...received, adopted: false }, complete: mine.init().catch(unreadable) };
  const before = mine.state;
  const complete = mine.importState(received.state, { persist: mine.untouched }).catch((e: unknown) => {
    unreadable(e);
    return mine.init();
  }).catch(unreadable);
  return { opened: { ...received, adopted: !mine.isDraft && mine.state !== before }, complete };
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
    let seen = () => {};
    /** Les meubles que le visiteur a sous les yeux sont là. */
    const inView = new Promise<void>((done) => { seen = done; });
    let viewer: HouseViewer;
    try {
      viewer = new HouseViewer(box, {
        onSelectFurniture: (uid) => latest.current.onFurniture(uid),
        onSelectSurface: (surface) => latest.current.onSurface(surface),
        onLayoutChange: () => setHouse((h) => ({ ...h, revision: h.revision + 1 })),
        onArrival: (arrival) => {
          if (arrival?.inView) seen();
          patch({ arriving: arrival?.share ?? null });
        },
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
      const received = share && layout ? await decodeShare(share, {
        catalog: data.furniture, plan, layout, styles: data.presets.furnitureStyles, ambiances: data.presets.ambiances, materials: data.materials.materials,
      }) : null;
      await viewer.load(property, data, plan);
      if (closed) return;
      patch({ viewer, plan });
      const mine = layout && viewer.openLayout(layout);
      const { opened, complete } = mine ? furnish(mine, received) : { opened: null, complete: Promise.resolve() };
      await Promise.race([complete, Promise.all([inView, wait(PATIENCE)]), wait(LIMIT)]);
      if (closed) return;
      await viewer.warmUp();
      if (closed) return;
      patch({ ready: true });
      if (opened) latest.current.onShared(opened, viewer);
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
