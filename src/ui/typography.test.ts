import { expect, test } from 'vitest';
import { frenchSpaces } from './typography';

test('les signes doubles et les guillemets restent collés à leur mot', () => {
  expect(frenchSpaces('Rien pour « lit » : essayez un autre mot ?')).toBe('Rien pour «\u00A0lit\u00A0»\u00A0: essayez un autre mot\u00A0?');
  expect(frenchSpaces('Un mur, un sol. 20 %')).toBe('Un mur, un sol. 20\u00A0%');
});
