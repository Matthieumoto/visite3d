/** Murs, portes et pièces de chaque étage, calculés une fois : lus dans le plan du bien, sinon dans la maison elle-même. */
import { shapeOf } from '../../layout/bodies';
import { levelSpace, type LevelSpace } from '../../layout/level';
import { isOutdoor, mustStayOut } from '../../layout/placement';
import { DEFAULT_CEILING } from '../../layout/suggest';
import type { FurnitureDef, PlanData } from '../../types';
import { spaceFromMeshes } from './meshSpace';
import type { FurnitureHost } from './types';

export class LevelSpaces {
  private readonly known = new Map<number, LevelSpace>();

  constructor(private readonly host: FurnitureHost, private readonly plan: PlanData | null) {}

  /** null : étage inconnu, ou maison pas encore chargée. */
  readonly of = (level: number): LevelSpace | null => {
    const space = this.known.get(level) ?? this.read(level);
    if (space) this.known.set(level, space);
    return space;
  };

  /** Étage où poser ce modèle : un arbre choisi depuis une chambre se plante au jardin. */
  levelFor(def: FurnitureDef, level: number): number {
    const space = this.of(level), shape = shapeOf('', level, def);
    if (!space || space.ground || !isOutdoor(shape) || !mustStayOut(space, shape)) return level;
    return this.plan?.levels.find(({ index }) => this.of(index)?.ground)?.index ?? level;
  }

  /** À appeler quand la maison change. */
  clear(): void {
    this.known.clear();
  }

  private read(level: number): LevelSpace | null {
    const asked = this.host.ceilingHeight?.(level) ?? 0;
    const height = Number.isFinite(asked) && asked > 0 ? asked : null;
    const planned = levelSpace(this.plan, level);
    if (planned) return height ? { ...planned, height } : planned;
    const group = this.host.levelGroup(level);
    return group && spaceFromMeshes(level, group, this.host.floorLocalY(level), height ?? DEFAULT_CEILING);
  }
}
