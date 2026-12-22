/** Espaces insécables du français : ni « : » ni guillemet ne se retrouve seul au bord d'une ligne. */
export const frenchSpaces = (text: string): string => text.replace(/ ([:;?!»%€])/g, '\u00A0$1').replace(/« /g, '«\u00A0');
