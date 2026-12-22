import { describe, expect, test } from 'vitest';
import { listingRef, MAX_PHOTOS, parseListing } from './lib/listing.mjs';

const PAGE = 'https://agence.example/biens/maison-vm3562';
const photo = (n) => `https://img.example/VM3562_${n}_original.jpg`;
const page = (body, head = '') => `<html><head>${head}</head><body>${body}</body></html>`;
const jsonLd = (data) => `<script type="application/ld+json">${JSON.stringify(data)}</script>`;

describe('lecture d’une annonce', () => {
  test('titre, caractéristiques, pièces et photos en haute définition', () => {
    const data = parseListing(page(`<h1>Maison  6 pi&egrave;ces</h1>
      <dl><dt>Prix</dt><dd>170 000 €</dd><dt>Surface habitable</dt><dd>128 m²</dd><dt>Référence</dt><dd>VM3562</dd><dt>DPE</dt><dd>classe D</dd></dl>
      <p>Romilly-sur-Seine (10100)</p>
      <table><tr><th>Pièce</th><th>Niveau</th><th>Surface</th></tr><tr><td>Séjour</td><td>RDC</td><td>33,5 m²</td></tr></table>
      <img src="${photo(1)}"><img src="${photo(2)}"><img src="${photo(1)}"><img src="https://img.example/logo_large.png">`), PAGE);
    expect(data).toMatchObject({
      url: PAGE, title: 'Maison 6 pièces', price: 170000, livingArea: 128, reference: 'VM3562', energyClass: 'D', postalCode: '10100',
      rooms: [{ name: 'Séjour', level: 'RDC', area: 33.5 }], photos: [photo(1), photo(2)],
    });
  });

  test('le JSON-LD passe avant la page', () => {
    const data = parseListing(page('<h1>Autre titre</h1>', jsonLd({ name: 'Maison', offers: { price: '170000' }, image: [photo(1), { url: photo(2) }] })), PAGE);
    expect(data).toMatchObject({ title: 'Maison', price: 170000, photos: [photo(1), photo(2)] });
  });

  test('un JSON-LD mal formé ne donne jamais autre chose que du texte', () => {
    const head = jsonLd({ name: { a: 1 }, description: ['x'], image: [null, 3, { url: 4 }, photo(1)] });
    const data = parseListing(page('<h1>Maison</h1>', head), PAGE);
    expect(data.title).toBe('Maison');
    expect(data.description).toBeUndefined();
    expect(data.photos).toEqual([photo(1)]);
  });

  test('les caractères de contrôle sont retirés : ils changeraient l’affichage du terminal', () => {
    expect(parseListing(page('<h1>&#27;[31mrouge&#7;</h1>'), PAGE).title).toBe('[31mrouge');
    expect(parseListing(page('', jsonLd({ name: 'a\u001b[2Jb' })), PAGE).title).toBe('a [2Jb');
  });

  test('le nombre de photos est borné', () => {
    const body = Array.from({ length: MAX_PHOTOS + 20 }, (_, i) => `<img src="${photo(i)}">`).join('');
    expect(parseListing(page(body), PAGE).photos).toHaveLength(MAX_PHOTOS);
  });

  test('page enregistrée sur le disque : son chemin n’est jamais publié, mais son nom peut donner la référence', () => {
    expect(parseListing(page('<h1>Maison</h1>'), '/Users/prenom/Bureau/vm3562.html')).toMatchObject({ url: null, reference: 'VM3562' });
  });
});

describe('nom du dossier d’une annonce', () => {
  test('la référence réelle garde son dossier', () => {
    expect(listingRef({ reference: 'VM3562', title: 'Maison' })).toBe('vm3562');
  });

  test.each([['../../../outside', 'outside'], ['/etc/passwd', 'etc-passwd'], ['..\\..\\outside', 'outside'], ['VA 16668', 'va-16668']])('« %s » devient « %s »', (reference, expected) => {
    expect(listingRef({ reference, title: 'Maison' })).toBe(expected);
  });

  test('sans référence utilisable, le titre sert de nom', () => {
    expect(listingRef({ reference: '../..', title: 'Maison à Romilly' })).toBe('maison-a-romilly');
    expect(listingRef({ reference: null, title: 'Maison à Romilly' })).toBe('maison-a-romilly');
  });

  test('ni référence ni titre utilisable : erreur', () => {
    expect(() => listingRef({ reference: '..', title: '' })).toThrow('sans référence ni titre');
    expect(() => listingRef({ reference: null, title: undefined })).toThrow('sans référence ni titre');
  });
});
