/** Centre la maison dans la partie de l'écran que les outils ne recouvrent pas. */
import { useEffect, type RefObject } from 'react';
import type { HouseViewer } from '../../three/HouseViewer';

export function usePanelInset(tools: RefObject<HTMLElement | null>, viewer: HouseViewer | null): void {
  useEffect(() => {
    const panel = tools.current;
    if (!panel || !viewer) return;
    const fit = () => {
      const { left, top } = panel.getBoundingClientRect();
      // Colonne à droite sur ordinateur, barre et volet en bas sur téléphone.
      viewer.setUiInset(left > 0 ? { right: window.innerWidth - left } : { bottom: window.innerHeight - top });
    };
    const observer = new ResizeObserver(fit);
    observer.observe(panel);
    return () => observer.disconnect();
  }, [tools, viewer]);
}
