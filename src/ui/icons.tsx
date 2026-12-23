/** Icônes du site, dessinées ici : même grille de 24, même trait, bouts ronds. */
import type { ReactNode } from 'react';

const SHAPES = {
  // Actions
  undo: <path d="M8.5 5 4.5 9l4 4M4.5 9H14a5.5 5.5 0 0 1 0 11h-3" />,
  redo: <path d="m15.5 5 4 4-4 4M19.5 9H10a5.5 5.5 0 0 0 0 11h3" />,
  share: <path d="M12 15V4m0 0L8 8m4-4 4 4M5 13v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5" />,
  link: <path d="M10 14a4 4 0 0 0 5.7 0l3.1-3.1a4 4 0 0 0-5.7-5.7L12 6.3M14 10a4 4 0 0 0-5.7 0l-3.1 3.1a4 4 0 0 0 5.7 5.7l1.1-1.1" />,
  check: <path d="m5 12.5 4.5 4.5L19 7.5" />,
  close: <path d="m6.5 6.5 11 11m0-11-11 11" />,
  plus: <path d="M12 5v14M5 12h14" />,
  search: <><circle cx="11" cy="11" r="6" /><path d="m15.5 15.5 4 4" /></>,
  rotateLeft: <path d="M5 5v4.5h4.5M5.4 9.5A7.5 7.5 0 1 1 4.6 14" />,
  rotateRight: <path d="M19 5v4.5h-4.5M18.6 9.5a7.5 7.5 0 1 0 .8 4.5" />,
  copy: <><rect x="8.5" y="8.5" width="11" height="11" rx="2.2" /><path d="M15.5 8.5V6.7a2.2 2.2 0 0 0-2.2-2.2H6.7a2.2 2.2 0 0 0-2.2 2.2v6.6a2.2 2.2 0 0 0 2.2 2.2h1.8" /></>,
  trash: <path d="M4.5 7h15M9.5 7V5a1.2 1.2 0 0 1 1.2-1.2h2.6A1.2 1.2 0 0 1 14.5 5v2M6.5 7l.8 11.3a2 2 0 0 0 2 1.9h5.4a2 2 0 0 0 2-1.9L17.5 7M10.3 11v5M13.7 11v5" />,
  swap: <path d="M4.5 8.5h13m0 0L14 5m3.5 3.5L14 12M19.5 15.5h-13m0 0L10 12m-3.5 3.5L10 19" />,
  reset: <path d="M4.5 12a7.5 7.5 0 1 0 2.6-5.7L4.5 8.5m0-4v4h4" />,
  info: <><circle cx="12" cy="12" r="8" /><path d="M12 11.2V16M12 8.1v.1" /></>,
  arrow: <path d="M4.5 12h15m0 0L14 6.5m5.5 5.5L14 17.5" />,
  expand: <path d="M14 4.5h5.5V10M10 19.5H4.5V14M19.5 4.5l-6 6M4.5 19.5l6-6" />,
  left: <path d="M14.5 5.5 8 12l6.5 6.5" />,
  right: <path d="M9.5 5.5 16 12l-6.5 6.5" />,
  up: <path d="M5.5 14.5 12 8l6.5 6.5" />,
  down: <path d="M5.5 9.5 12 16l6.5-6.5" />,
  eye: <><path d="M2.8 12S6 6 12 6s9.2 6 9.2 6-3.2 6-9.2 6-9.2-6-9.2-6Z" /><circle cx="12" cy="12" r="2.6" /></>,

  // Navigation dans la maison
  walk: <><circle cx="13" cy="4.6" r="1.7" /><path d="M8 11.5 11 8.6l2.7.5 1.6 2.9 2.7 1M12 8.9l-1.2 5 3 2.6.9 4M10.8 13.9 9.6 17 7 20.2" /></>,
  model: <path d="M12 3.5 4.5 7.8v8.4l7.5 4.3 7.5-4.3V7.8L12 3.5ZM4.7 8 12 12.2 19.3 8M12 12.2v8" />,
  exploded: <path d="M12 3 4.5 6.5 12 10l7.5-3.5L12 3ZM4.5 12l7.5 3.5 7.5-3.5M4.5 17.3l7.5 3.5 7.5-3.5" />,
  plan: <path d="M4.5 4.5h15v15h-15v-15Zm0 8.5h6m3.5 0h5.5M12.3 4.5v5M12.3 13v6.5" />,
  door: <><path d="M6.5 20V5.2A1.2 1.2 0 0 1 7.7 4h8.6a1.2 1.2 0 0 1 1.2 1.2V20M4 20h16" /><path d="M14.3 12v.1" /></>,
  home: <path d="M4 11.3l8-6.8 8 6.8M6 9.8v8.7a1.2 1.2 0 0 0 1.2 1.2h9.6a1.2 1.2 0 0 0 1.2-1.2V9.8M10 19.5v-5h4v5" />,

  // Onglets
  sofa: <path d="M5.5 11V8A2.5 2.5 0 0 1 8 5.5h8A2.5 2.5 0 0 1 18.5 8v3M5.3 11a2 2 0 0 0-2 2v3.5h17.4V13a2 2 0 0 0-4 0v1H7.3v-1a2 2 0 0 0-2-2ZM5.5 16.5V19M18.5 16.5V19" />,
  roller: <path d="M5 4.5h11.5v5H5v-5ZM16.5 7H19v5h-7v2.5M10.5 14.5h3V20h-3v-5.5Z" />,
  swatches: <path d="M4.5 4.5H10v12a2.75 2.75 0 0 1-5.5 0v-12ZM10 9.3l4-4 3.9 3.9-8.7 8.9M13.6 14.5h5.9V20H7.3M7.25 16.4v.1" />,
  sun: <><circle cx="12" cy="12" r="3.7" /><path d="M12 3.5v1.8M12 18.7v1.8M3.5 12h1.8M18.7 12h1.8M6 6l1.3 1.3M16.7 16.7 18 18M18 6l-1.3 1.3M7.3 16.7 6 18" /></>,
  sunrise: <path d="M3.5 17.5h17M7 17.5a5 5 0 0 1 10 0M12 9V4.5M9.7 6.8 12 4.5l2.3 2.3M4.8 11.3l1.5 1M19.2 11.3l-1.5 1M7 20.5h10" />,
  sunset: <path d="M3.5 17.5h17M7 17.5a5 5 0 0 1 10 0M12 4.5V9M9.7 6.7 12 9l2.3-2.3M4.8 11.3l1.5 1M19.2 11.3l-1.5 1M7 20.5h10" />,
  moon: <path d="M19.3 14.3A7.8 7.8 0 0 1 9.7 4.7a7.8 7.8 0 1 0 9.6 9.6Z" />,

  // Familles de meubles
  seating: <path d="M7 12V6.5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2V12M6 12h12v3.5H6V12ZM7.5 15.5v4M16.5 15.5v4" />,
  table: <path d="M3.5 8h17v2.5h-17V8ZM6 10.5V19M18 10.5V19" />,
  bed: <path d="M3.5 18.5v-13M3.5 15.5h17v3M20.5 15.5V13a3 3 0 0 0-3-3H10v5.5M6.8 12.3a1.6 1.6 0 1 0 0-3.2 1.6 1.6 0 0 0 0 3.2Z" />,
  storage: <path d="M6 3.5h12V19H6V3.5ZM12 3.5V19M10 11v1.5M14 11v1.5M7.5 19v1.5M16.5 19v1.5" />,
  kitchen: <path d="M4 10.5h16V20H4v-9.5ZM4 14h16M12 14v6M8.5 7.5c0-1 1-1 1-2s-1-1-1-2M13.5 7.5c0-1 1-1 1-2s-1-1-1-2" />,
  bathroom: <path d="M3.5 12h17v1.5a5 5 0 0 1-5 5h-7a5 5 0 0 1-5-5V12ZM6 12V6a2 2 0 0 1 4 0M8 18.5l-.8 2M16 18.5l.8 2" />,
  textile: <path d="M5.5 5.5h13v13h-13v-13ZM8.5 8.5h7v7h-7v-7ZM5.5 3.5v2M9.8 3.5v2M14.2 3.5v2M18.5 3.5v2M5.5 18.5v2M9.8 18.5v2M14.2 18.5v2M18.5 18.5v2" />,
  lighting: <path d="M12 3.5V7M5.8 14.5a6.2 7.5 0 0 1 12.4 0H5.8ZM9.8 14.5a2.2 2.2 0 0 0 4.4 0M7 18.5l-1 1.2M12 19v1.7M17 18.5l1 1.2" />,
  plant: <path d="M8 15.5h8l-.9 5H8.9l-.9-5ZM12 15.5V8M12 11.5c-3.3 0-5-1.7-5-4.8 3.3 0 5 1.7 5 4.8ZM12 9.5c0-3.3 1.7-5.5 5-5.5 0 3.6-1.7 5.5-5 5.5Z" />,
  decor: <path d="M4.5 4.5h15v15h-15v-15ZM7.5 14.5l3-3 2.5 2.5 1.5-1.5 2 2M7.5 7.5h9v9h-9v-9Z" />,
  leisure: <><circle cx="12" cy="12" r="7.5" /><path d="M12 4.5v15M4.5 12h15M6.7 6.7c2.7 2.8 2.7 7.8 0 10.6M17.3 6.7c-2.7 2.8-2.7 7.8 0 10.6" /></>,
  utility: <path d="M14.5 7.5a4 4 0 0 1 5-3.8L17 6.2l.8 2 2 .8 1.4-1.4a4 4 0 0 1-5.6 3.7L7.4 19.5a1.7 1.7 0 0 1-2.4-2.4l8.7-8.7a4 4 0 0 1 .8-.9Z" />,
  outdoor: <path d="M12 20.5v-6M12 14.5c-4 0-6.5-1.9-6.5-4.8 0-2 1.3-3.3 2.8-3.7.4-1.8 1.8-2.5 3.7-2.5s3.3.7 3.7 2.5c1.5.4 2.8 1.7 2.8 3.7 0 2.9-2.5 4.8-6.5 4.8ZM8.5 20.5h7" />,
} satisfies Record<string, ReactNode>;

export type IconName = keyof typeof SHAPES;

/** Icône décorative : le bouton qui la porte donne le nom accessible. */
export function Icon({ name, size = 22 }: { name: IconName; size?: number }) {
  return (
    <svg className="icon" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {SHAPES[name]}
    </svg>
  );
}
