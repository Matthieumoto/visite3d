/** Lien vers la maison telle que le visiteur l'a arrangée. */
import { encodeShare } from '../../layout/share';
import { href } from '../../router';
import type { LayoutStateV2 } from '../../types';

/** Rejette avec un message lisible si l'aménagement ne tient pas dans un lien. */
export async function shareLink(propertyId: string, state: LayoutStateV2): Promise<string> {
  const { origin, pathname } = window.location;
  return `${origin}${pathname}${href.visit(propertyId, { a: await encodeShare(state) })}`;
}

const isAbort = (error: unknown) => error instanceof DOMException && error.name === 'AbortError';

/** Feuille de partage du téléphone, sinon copie. Rend ce qui s'est passé ; `cancelled` si le visiteur a renoncé. */
export async function sendLink(title: string, url: string, touch: boolean): Promise<'shared' | 'copied' | 'cancelled' | 'refused'> {
  if (touch && typeof navigator.share === 'function') {
    try {
      await navigator.share({ title, url });
      return 'shared';
    } catch (error) {
      if (isAbort(error)) return 'cancelled';
      // Partage indisponible malgré tout : on se rabat sur la copie.
    }
  }
  try {
    await navigator.clipboard.writeText(url);
    return 'copied';
  } catch {
    return 'refused';
  }
}
