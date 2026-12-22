/**
 * La vraie maison en 3D sur l'accueil. L'image s'affiche d'abord ; la 3D la remplace quand elle est prête, seulement sur
 * un ordinateur et jamais en économie de données. En dehors de l'écran, elle s'arrête.
 */
import { useEffect, useState, type RefObject } from 'react';
import { loadLayout, loadPlan } from '../../data';
import type { HouseViewer } from '../../three/HouseViewer';
import type { AppData, Property } from '../../types';

const ROOMY = '(min-width: 900px) and (pointer: fine)';

interface Connection {
  saveData?: boolean;
  effectiveType?: string;
}

function canRunLive(): boolean {
  const { connection } = navigator as Navigator & { connection?: Connection };
  return window.matchMedia(ROOMY).matches && !connection?.saveData && !/2g/.test(connection?.effectiveType ?? '');
}

/** Laisse la page s'afficher avant de charger la 3D. */
const whenIdle = (run: () => void): (() => void) => {
  if (typeof requestIdleCallback === 'undefined') {
    const timer = window.setTimeout(run, 600);
    return () => window.clearTimeout(timer);
  }
  const id = requestIdleCallback(run, { timeout: 2500 });
  return () => cancelIdleCallback(id);
};

export function useLiveHouse(mount: RefObject<HTMLElement | null>, data: AppData | null, property: Property | null): HouseViewer | null {
  const [ready, setReady] = useState<HouseViewer | null>(null);

  useEffect(() => {
    const box = mount.current;
    if (!box || !data || !property?.model || !canRunLive()) return;
    let viewer: HouseViewer | null = null;
    let closed = false;
    const watcher = new IntersectionObserver(([entry]) => viewer?.setActive(entry!.isIntersecting));

    const start = async () => {
      const [{ HouseViewer: Viewer }, layout, plan] = await Promise.all([import('../../three/HouseViewer'), loadLayout(property.id), loadPlan(property.id)]);
      if (closed) return;
      viewer = new Viewer(box, {}, { showcase: true });
      await viewer.load(property, data, plan);
      if (closed) return;
      // `keep: false` : l'accueil montre l'aménagement d'origine et n'enregistre rien.
      if (layout) await viewer.openLayout(layout, { keep: false })?.init();
      if (closed) return;
      await viewer.warmUp();
      if (closed) return;
      watcher.observe(box);
      Object.assign(window, { __viewer: viewer });   // prises de vues et tests, comme sur la page de visite
      setReady(viewer);
    };
    const cancel = whenIdle(() => {
      start().catch((e: unknown) => console.warn('Maison 3D indisponible, l’image reste.', e));
    });

    return () => {
      closed = true;
      cancel();
      watcher.disconnect();
      viewer?.dispose();
      Object.assign(window, { __viewer: null });
      setReady(null);
    };
  }, [mount, data, property]);

  return ready;
}
