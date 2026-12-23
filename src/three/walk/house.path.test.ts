/** Vraie maison, meublée comme elle est livrée : le premier trajet du visiteur, tout droit de l'entrée au jardin. */
import { expect, test } from 'vitest';
import { enter, loadHouse, loadPlan, planDoors, realFurniture } from './__fixtures__/house';

const FRAME = 1 / 60;
const plan = loadPlan();
const furniture = realFurniture();
const { doors, walk } = enter(await loadHouse(), () => furniture);
const toGarden = planDoors(plan).find((d) => d.name === 'cuisine_jardin')!;

test.each([-0.2, -0.1, 0, 0.1, 0.2])('décalé de %d m, on arrive au jardin sans jamais rester sur place', (aside) => {
  const { at: [x, y] } = plan.spawn;
  doors.update(0, null);
  doors.closeAll({ instant: true });
  walk.teleport(x + aside, 0, -y);
  let still = 0, longest = 0;
  for (let t = 0; t < 6; t += FRAME) {
    const from = walk.feet.clone();
    walk.update(FRAME, { forward: 1, strafe: 0 }, 0);
    doors.update(FRAME, walk.player);
    still = t > 0.5 && walk.feet.distanceTo(from) < 0.002 ? still + FRAME : 0;
    longest = Math.max(longest, still);
    if (walk.feet.z < toGarden.z - 0.6) break;
  }
  expect(walk.feet.z).toBeLessThan(toGarden.z - 0.6);
  expect(longest).toBeLessThan(0.3);
});
