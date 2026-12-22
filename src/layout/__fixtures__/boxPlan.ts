/**
 * Petit logement de test, facile à calculer de tête :
 *   pièce « a » de [0, 0] à [4, 3], cloison de 0,1 m, pièce « b » de [4.1, 0] à [7.1, 3]. Hauteur 2,5 m.
 *   Porte « rue » (0,8 m) au sud, centrée en x = 1 ; fenêtre au nord centrée en x = 2 (allège 0,9 m) ;
 *   porte « cloison » (0,8 m) centrée en y = 1,5.
 */
import type { FurnitureDef, PlanData, PlanOpening, Point2 } from '../../types';
import { bodyAt, shapeOf, type Body, type Pose } from '../bodies';
import { fakeDef } from './realData';

const opening = (name: string, type: PlanOpening['type'], at: Point2, dir: Point2, thickness: number, change: Partial<PlanOpening> = {}): PlanOpening => ({
  name, type, at, dir, width: 0.8, sill: type === 'window' ? 0.9 : 0, height: type === 'window' ? 1.25 : 2.1, thickness, ...change,
});

export const boxPlan = (): PlanData => ({
  version: 1,
  id: 'boite',
  spawn: { at: [1, 0.5], yaw: 0 },
  levels: [{
    index: 0, name: 'Rez-de-chaussée', z: 0, height: 2.5,
    footprint: [[-0.2, -0.2], [7.3, -0.2], [7.3, 3.2], [-0.2, 3.2]],
    walls: [
      { name: 'sud', from: [-0.2, -0.1], to: [7.3, -0.1], thickness: 0.2, exterior: true, openings: [opening('rue', 'door', [1, -0.1], [1, 0], 0.2)] },
      { name: 'est', from: [7.2, -0.2], to: [7.2, 3.2], thickness: 0.2, exterior: true, openings: [] },
      { name: 'nord', from: [7.3, 3.1], to: [-0.2, 3.1], thickness: 0.2, exterior: true, openings: [opening('fenetre', 'window', [2, 3.1], [-1, 0], 0.2)] },
      { name: 'ouest', from: [-0.1, 3.2], to: [-0.1, -0.2], thickness: 0.2, exterior: true, openings: [] },
      { name: 'cloison', from: [4.05, 0], to: [4.05, 3], thickness: 0.1, openings: [opening('cloison', 'door', [4.05, 1.5], [0, 1], 0.1)] },
    ],
    rooms: [
      { id: 'a', name: 'Séjour', polygon: [[0, 0], [4, 0], [4, 3], [0, 3]] },
      { id: 'b', name: 'Chambre', polygon: [[4.1, 0], [7.1, 0], [7.1, 3], [4.1, 3]] },
    ],
    railings: [], stairs: [], stairwells: [],
  }],
});

/** Objet posé pour un test : `size` = [largeur, hauteur, profondeur]. */
export function placed(uid: string, size: [number, number, number], at: Point2, change: Partial<FurnitureDef> = {}, pose: Partial<Pose> = {}): Body {
  return bodyAt(shapeOf(uid, 0, fakeDef(uid, { dimensions: size, ...change })), { x: at[0], y: at[1], rot: 0, z: 0, ...pose });
}
