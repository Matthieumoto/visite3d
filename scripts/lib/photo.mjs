/**
 * Téléchargement d'une photo dont l'adresse vient d'une page web, donc de n'importe qui. HTTPS est obligatoire, redirections
 * comprises : un appareil du réseau local n'a pas de certificat valable, on ne peut donc pas lui faire répondre par ce biais.
 */
const MAX_BYTES = 25 * 1024 * 1024;
const MAX_REDIRECTS = 3;
const TIMEOUT_MS = 30_000;

/** JPEG, PNG ou WebP, d'après les premiers octets : le type annoncé par le serveur ne prouve rien. */
export function isPhoto(data) {
  const text = data.toString('latin1', 0, 12);
  return text.startsWith('\xff\xd8\xff') || text.startsWith('\x89PNG\r\n\x1a\n') || (text.startsWith('RIFF') && text.endsWith('WEBP'));
}

async function readPhoto(response, maxBytes) {
  const chunks = [];
  let size = 0;
  for await (const chunk of response.body ?? []) {
    size += chunk.length;
    if (size > maxBytes) throw new Error(`photo de plus de ${maxBytes} octets`);
    chunks.push(chunk);
  }
  const data = Buffer.concat(chunks);
  if (!isPhoto(data)) throw new Error("la réponse n'est pas une image JPEG, PNG ou WebP");
  return data;
}

/** Contenu de la photo `url`. `get` et `maxBytes` ne servent qu'aux tests. */
export async function fetchPhoto(url, { headers = {}, get = fetch, maxBytes = MAX_BYTES } = {}) {
  const signal = AbortSignal.timeout(TIMEOUT_MS);
  let target = new URL(url);
  for (let hop = 0; hop <= MAX_REDIRECTS; hop++) {
    if (target.protocol !== 'https:') throw new Error(`adresse refusée, HTTPS obligatoire : ${target}`);
    const response = await get(target, { headers, signal, redirect: 'manual' });
    if (response.ok) return readPhoto(response, maxBytes);
    const location = response.headers.get('location');
    await response.body?.cancel();
    if (response.status < 300 || response.status >= 400 || !location) throw new Error(`réponse ${response.status}`);
    target = new URL(location, target);
  }
  throw new Error('trop de redirections');
}
