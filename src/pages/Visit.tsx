/** Page d'un bien : la maison en plein écran, et de quoi la visiter, la meubler, la peindre, l'éclairer et la partager. */
import { useCallback, useEffect, useRef, useState } from 'react';
import { href } from '../router';
import { SITE } from '../config';
import { formatPrice } from '../data';
import { NO_ROOM } from '../three/FurnitureManager';
import type { Touched, ViewMode } from '../three/HouseViewer';
import { reveal } from '../three/onScreen';
import type { LampMode } from '../three/render/lighting';
import type { AppData, FurnitureDef, Property } from '../types';
import { Choice } from '../ui/controls';
import { Icon } from '../ui/icons';
import { AmbianceTab } from '../ui/visit/AmbianceTab';
import { Arriving, Progress } from '../ui/visit/Arriving';
import type { ScreenPoint } from '../ui/visit/Catalogue';
import { FloorPicker } from '../ui/visit/FloorPicker';
import { FpsMeter } from '../ui/visit/FpsMeter';
import { FurnitureTab } from '../ui/visit/FurnitureTab';
import { HouseTab } from '../ui/visit/HouseTab';
import { ItemBar } from '../ui/visit/ItemBar';
import { Joystick } from '../ui/visit/Joystick';
import { LayoutNotice } from '../ui/visit/LayoutNotice';
import { LightTab } from '../ui/visit/LightTab';
import { Message, useNote } from '../ui/visit/Message';
import { MiniMap, type Walker } from '../ui/visit/MiniMap';
import { roomOf } from '../ui/visit/inventory';
import { DEFAULT_LIGHT, dateOf, momentCode, momentFrom, type LightSetting, type Moment } from '../ui/visit/moment';
import { stepToward, STEP, type Direction } from '../ui/visit/nudge';
import { PaintTab, type Painting } from '../ui/visit/PaintTab';
import { Rail, type Tab } from '../ui/visit/Rail';
import { TopBar } from '../ui/visit/TopBar';
import { WalkHint } from '../ui/visit/WalkHint';
import { walkBack } from '../ui/visit/walkBack';
import { catchFocus, focusSoon } from '../ui/visit/focus';
import { parsePlace, placeGroups, placeOf, roomPlace, type Place } from '../ui/visit/places';
import { noRoomFor, sameSide, whereIs, wishFor } from '../ui/visit/placing';
import { sendLink, shareLink } from '../ui/visit/shareLink';
import { DEFAULT_SITE, useHouse } from '../ui/visit/useHouse';
import { usePanelInset } from '../ui/visit/usePanelInset';
import { useShortcuts } from '../ui/visit/useShortcuts';
import { inText, named } from '../ui/visit/wording';
import '../styles/visit.css';

const WIDE = '(min-width: 1081px)';
/** Hauteur du soleil (degrés) sous laquelle le ciel rosit. */
const LOW_SUN = 12;
/** Couleur du fond autour de la maquette, d'après la hauteur du soleil. */
const skyOf = (altitude = 90) => (altitude <= 0 ? 'nuit' : altitude < LOW_SUN ? 'couchant' : 'jour');

/** Volet en bas de l'écran, par-dessus la maison (visit.css). */
const SHEET = '(max-width: 960px) and (min-height: 501px)';
const TOUCH = '(pointer: coarse)';
const matches = (query: string) => window.matchMedia(query).matches;

/** Un appui sur une flèche tourne d'autant autour de la maison : à côté, puis au-dessus (rad). */
const LOOK: Record<Direction, [number, number]> = { left: [0.2, 0], right: [-0.2, 0], up: [0, 0.12], down: [0, -0.12] };
/** Sans nouvel appui pendant ce temps, le déplacement est terminé (ms). */
const PUSH_PAUSE = 400;
/** L'adresse attend que le curseur de l'heure s'arrête (ms) : Safari lève une erreur au-delà de 100 écritures en 30 s. */
const HOUR_PAUSE = 300;

const VIEWS = [
  { value: 'model', label: 'Maquette', icon: 'model' },
  { value: 'exploded', label: 'Éclatée', icon: 'exploded' },
  { value: 'plan', label: 'Plan', icon: 'plan' },
] as const satisfies readonly { value: ViewMode; label: string; icon: string }[];

const NOWHERE: Walker = { at: [0, 0], yaw: 0 };

/** Heure et lampes que demande l'adresse. */
const lightIn = (params: URLSearchParams): LightSetting => momentFrom(params.get('h')) ?? DEFAULT_LIGHT;

/** Nom court : « Myosotis, maison familiale » ou « Maison de village « Myosotis » » → « Myosotis ». */
const nameOf = ({ title }: Property) => /«\s*(.+?)\s*»/.exec(title)?.[1] ?? title.split(',')[0];

interface Props {
  data: AppData;
  property: Property;
  /** Réglages de l'adresse : `piece`, `niveau`, `toit=0`, `meubles=0`, `a` (aménagement partagé), `h` (heure et lampes), `fps`. */
  params: URLSearchParams;
}

export function Visit({ data, property, params }: Props) {
  const scene = useRef<HTMLDivElement>(null);
  const tools = useRef<HTMLElement>(null);
  const [note, say] = useNote();
  /** Dans l'annonce d'une agence : la maison d'abord, le catalogue si on le demande. */
  const embedded = params.has('integre');
  const [tab, setTab] = useState<Tab | null>(() => (matches(WIDE) && !params.has('piece') && !embedded ? 'meubles' : null));
  const [selected, setSelected] = useState<string | null>(null);
  /** La fiche du meuble choisi est ouverte ; sinon le catalogue reste affiché. */
  const [editing, setEditing] = useState(false);
  const firstRoom = property.levels[0]?.rooms[0]?.id ?? '';
  const [painting, setPainting] = useState<Painting>({ place: roomPlace(firstRoom), side: 'wall' });
  const [viewedRoom, setViewedRoom] = useState<string | null>(null);
  const [focus, setFocus] = useState<number | null>(null);
  const [view, setView] = useState<ViewMode>('model');
  const [furnished, setFurnished] = useState(true);
  const [moment, setMoment] = useState(() => lightIn(params).moment);
  const [sun, setSun] = useState<{ altitude: number; azimuth: number } | null>(null);
  const [lamps, setLamps] = useState(() => lightIn(params).lamps);
  /** Heure et lampes, comme l'adresse et le lien partagé les portent. */
  const h = momentCode(moment, lamps);
  /** Le visiteur sait marcher : plus besoin de lui dire comment. */
  const [learnt, setLearnt] = useState(false);
  const onLearnt = useCallback(() => setLearnt(true), []);
  const forgetLink = useCallback(() => window.history.replaceState(null, '', href.visit(property.id, { h, integre: embedded ? '1' : undefined })), [property.id, h, embedded]);

  const house = useHouse(scene, data, property, params.get('a'), {
    onFurniture: (uid) => {
      setSelected(uid);
      if (uid && tab) editItem();
    },
    onSurface: (surface) => { if (surface && !selected) touchSurface(surface); },
    onShared: (result, { layout: opened }) => {
      // S'il avait déjà changé des choses, le visiteur choisit entre les deux (LayoutNotice). Jusque-là l'adresse garde le lien :
      // recharger la page rouvre la maison reçue.
      if (!opened?.isDraft) forgetLink();
      if (!result.ok) return say(result.error);
      const original = { label: 'Voir celle d’origine', run: () => { void opened?.resetAll(); } };
      if (!opened?.isDraft) say({ text: 'Voici la maison telle qu’on vous l’a envoyée.', actions: result.adopted ? [original] : [] });
      if (result.dropped) say({ text: `${result.dropped > 1 ? `${result.dropped} retouches n’ont` : 'Une retouche n’a'} pas pu être reprise${result.dropped > 1 ? 's' : ''} : la maison a changé depuis.`, later: true });
    },
  });
  const { viewer, plan, mode } = house;
  const layout = viewer?.layout ?? null;
  const walking = mode === 'walk';
  const here = walking ? house.room : viewedRoom;
  const rooms = property.levels.flatMap((l) => l.rooms);
  const placed = selected ? layout?.get(selected) ?? null : null;

  const openLevel = useCallback((index: number | null) => {
    setFocus(index);
    viewer?.setFocusLevel(index);
  }, [viewer]);
  const showFurniture = useCallback((on: boolean) => {
    setFurnished(on);
    viewer?.setFurnished(on);
  }, [viewer]);
  const goTo = useCallback((room: string) => {
    viewer?.goTo(room);
    if (viewer?.getMode() !== 'orbit') return;
    setViewedRoom(room);
    setFocus(viewer.getFocusLevel());
  }, [viewer]);
  const light = useCallback((next: Moment) => {
    setMoment(next);
    setSun(viewer?.setSun(dateOf(next, new Date().getFullYear()), property.site ?? DEFAULT_SITE) ?? null);
  }, [viewer, property]);
  const lightLamps = useCallback((next: LampMode) => {
    setLamps(next);
    viewer?.setLampMode(next);
  }, [viewer]);
  // Rechargée ou envoyée, l'adresse garde l'heure. `replaceState` ne prévient pas le routeur : la maison ne se recharge pas.
  useEffect(() => {
    const writing = window.setTimeout(() => window.history.replaceState(null, '', href.withHour(window.location.hash, h)), HOUR_PAUSE);
    return () => window.clearTimeout(writing);
  }, [h]);
  usePanelInset(tools, viewer);
  const walker = useCallback(() => viewer?.place ?? NOWHERE, [viewer]);

  // En changeant de façon de voir, on retrouve toute la maison.
  useEffect(() => setViewedRoom(null), [mode]);
  /** Après une première marche, « À pied » ramène où l'on était, et non plus à l'entrée. */
  const hasWalked = useRef(false);
  useEffect(() => { if (walking) hasWalked.current = true; }, [walking]);

  // Une fois la maison chargée : sa lumière, puis ce que demande l'adresse.
  useEffect(() => {
    if (!viewer) return;
    const asked = lightIn(params);
    light(asked.moment);
    lightLamps(asked.lamps);
    const room = params.get('piece');
    const level = params.get('toit') === '0' ? property.levels.at(-1)?.index : params.has('niveau') ? Number(params.get('niveau')) : undefined;
    if (params.get('meubles') === '0') showFurniture(false);
    if (room && property.levels.some((l) => l.rooms.some((r) => r.id === room))) {
      viewer.setMode('walk');
      viewer.goTo(room);
    } else if (property.levels.some((l) => l.index === level)) openLevel(level!);
  }, [viewer, params, property, light, lightLamps, showFurniture, openLevel]);

  function choose(uid: string | null) {
    viewer?.selectUid(uid);
    setSelected(uid);
  }
  function changeMode(next: typeof mode) {
    choose(null);
    setEditing(false);
    if (next !== 'walk') return viewer?.setMode(next);
    if (viewer) walkBack(viewer, { room: viewedRoom, hasWalked: hasWalked.current });
    setView('model');
  }
  function editItem() {
    setEditing(true);
    setTab('meubles');
  }
  function letGo() {
    choose(null);
    setEditing(false);
    catchFocus();
  }
  function pickFromList(uid: string) {
    if (!furnished) showFurniture(true);
    const item = layout?.presentItems().find((i) => i.uid === uid);
    const room = item && roomOf(item, plan);
    if (walking) viewer?.lookAt(uid);
    else if (room) {
      if (room.id !== viewedRoom) goTo(room.id);
    } else if (item) {
      setViewedRoom(null);
      openLevel(item.level);
      viewer?.lookAt(uid);
    }
    choose(uid);
    editItem();
    focusSoon('.fiche .nom');
  }
  function openTab(next: Tab | null) {
    focusSoon(next ? '.volet h2' : `.rail [data-onglet="${tab}"]`);
    setTab(next);
    setEditing(false);
    // Des murs à peindre ne se voient pas dans une maison fermée.
    const place = next === 'couleurs' ? parsePlace(painting.place, property) : null;
    if (place?.kind === 'room' && !walking && focus === null) goTo(place.id);
  }
  function touchSurface(surface: Touched) {
    const { place, side } = placeOf(surface);
    const paint = () => {
      setPainting({ place, side: side ?? painting.side });
      setTab('couleurs');
    };
    if (tab === 'couleurs') return paint();
    const name = placeGroups(property).flatMap((g) => g.places).find((p) => p.id === place)?.name ?? '';
    say({ text: side ? `${side === 'wall' ? 'Mur' : 'Sol'}, ${name.toLowerCase()}` : name, actions: [{ label: 'Changer la couleur', run: paint }] });
  }
  function showPlace(next: Painting, place?: Place) {
    setPainting(next);
    if (place?.kind === 'room') goTo(place.id);
    else if (place?.kind === 'house' && !walking && place.target !== 'door' && place.target !== 'stairs') openLevel(null);
  }

  const undo = { label: 'Annuler', run: () => { layout?.undo(); } };
  async function add(def: FurnitureDef, point?: ScreenPoint) {
    if (!viewer || !layout) return;
    const target = point && viewer.planPointAt(point.x, point.y);
    if (point && !target) return say('Lâchez le meuble dans la maison ou au jardin.');
    if (!furnished) showFurniture(true);
    const spot = target ? { ...target, aimed: true } : wishFor(def, plan, { walker: walking ? viewer.place : null, room: viewedRoom, level: focus });
    // Proposé dans un seul coloris (« canapé bleu ») : il se pose dans celui-là. Sinon, celui de l'ambiance.
    const wish = { ...spot, variant: def.variants.length === 1 ? def.defaultVariant : undefined };
    const present = (uid: string | null) => layout.presentItems().find((i) => i.uid === uid);
    const refused = () => say(layout.refusal ?? 'Ce meuble n’a pas pu être posé.');
    const show = (uid: string) => {
      const item = present(uid), placed = layout.get(uid);
      if (!item || !placed) return;
      const there = whereIs(plan, item), here = viewer.getMode() === 'walk' ? whereIs(plan, viewer.place) : null;
      if (!here && !there.outside && viewer.getFocusLevel() !== item.level) openLevel(item.level);
      choose(uid);
      setEditing(false);
      if (matches(SHEET)) setTab(null);
      const stance = here && !target ? layout.stance(uid, viewer.place.at) : null;
      if (!target && (!here || sameSide(here, there)) && reveal(viewer, placed, there, stance) && there.outside) setViewedRoom(null);
      say({ text: `${def.name} : c’est posé${there.name ? ` (${inText(there.name)})` : ''}.`, actions: [undo] });
    };
    const swap = async (old: string) => ((await layout.replace(old, def.id, wish.variant)) ? show(old) : refused());

    const uid = await layout.add(def.id, wish);
    if (uid) return show(uid);
    if (layout.refusal !== NO_ROOM) return refused();
    const rival = present(layout.rival(def.id, wish));
    say({
      text: noRoomFor(def, plan, wish, { touch: matches(TOUCH), rival }),
      actions: rival && [{ label: `Remplacer ${named(rival.label)}`, run: () => void swap(rival.uid) }],
    });
  }
  async function duplicate() {
    const uid = selected && (await layout?.duplicate(selected));
    if (uid) choose(uid);
    else if (layout?.refusal) say(layout.refusal);
  }
  function remove() {
    if (!placed) return;
    layout?.remove(placed.uid);
    say({ text: `${placed.def.name} : retiré.`, actions: [undo] });
    catchFocus();
  }
  function rotate(degrees: number) {
    if (placed && !layout?.rotate(placed.uid, degrees)) say(layout?.refusal ?? 'Pas la place de le tourner ici.');
  }
  const pushing = useRef(0);
  function push(direction: Direction, size = STEP.full) {
    if (!viewer || !placed) return;
    if (!viewer.pushSelected(...stepToward(direction, viewer.azimuth, size))) say('Ça bloque de ce côté.');
    // Plusieurs pas de suite ne font qu'une étape à annuler.
    window.clearTimeout(pushing.current);
    pushing.current = window.setTimeout(() => layout?.saveMove(placed.uid), PUSH_PAUSE);
  }
  async function share() {
    try {
      const url = layout ? await shareLink(property.id, layout.exportState(), h) : window.location.href;
      const outcome = await sendLink(`${nameOf(property)}, en 3D`, url, matches(TOUCH));
      if (outcome === 'copied') say('Lien copié. Il ouvre la maison telle que vous l’avez arrangée.');
      if (outcome === 'refused') window.prompt('Copiez ce lien :', url);
    } catch (error) {
      say(error instanceof Error ? error.message : 'Le lien n’a pas pu être créé.');
    }
  }

  const canRotate = !!placed && !['wall', 'ceiling'].includes(placed.def.mount ?? 'floor');
  useShortcuts({
    undo: undo.run, redo: () => { layout?.redo(); },
    ...(placed && { remove, duplicate: () => void duplicate(), rotate: canRotate ? rotate : undefined }),
    ...(!walking && {
      ...(placed ? { push } : { look: (direction) => { viewer?.orbit.turn(...LOOK[direction]); } }),
      zoom: (factor) => { viewer?.orbit.zoom(factor); },
      close: placed ? letGo : tab ? () => openTab(null) : undefined,
    }),
  });

  if (house.error) return <div className="attente"><h1>{nameOf(property)}</h1><p>{house.error}</p>{!embedded && <a className="btn" href={href.home}>Retour à l’accueil</a>}</div>;
  const level = plan?.levels.find((l) => l.index === house.level);
  const doorAction = house.door?.open ? 'Fermer la porte' : 'Ouvrir la porte';
  const hint = walking && house.ready && !learnt && !placed && <WalkHint touch={matches(TOUCH)} walker={walker} onDone={onLearnt} />;
  const views = <Choice label="Vue de la maison" value={view} options={VIEWS} onChange={(v) => { setView(v); setViewedRoom(null); viewer?.setView(v); }} />;
  return (
    <main className={`visite${tab ? ' ouvert' : ''}`} data-mode={mode} data-ciel={skyOf(sun?.altitude)}>
      <title>{`${nameOf(property)}, visite 3D | ${SITE.brand}`}</title>
      <div className="scene" ref={scene} tabIndex={0} role="application" aria-label="La maison en 3D. Les flèches la font tourner, plus et moins l’approchent." />

      <div className="dessus">
        <TopBar
          name={nameOf(property)} price={formatPrice(property.price)} fullPage={embedded ? href.visit(property.id, { h }) : undefined} onShare={() => void share()}
          onUndo={layout?.canUndo ? undo.run : undefined} onRedo={layout?.canRedo ? () => { layout.redo(); } : undefined}
        />
        {layout && house.ready && <LayoutNotice layout={layout} revision={house.revision} onShare={() => void share()} onSettled={forgetLink} say={say} />}
        <Message note={note} onClose={() => say(null)} />
        {house.ready && house.arriving !== null && !note && <Arriving share={house.arriving} />}

        {/* Au doigt, la manette et la porte prennent le bas de l'écran : la consigne se lit en haut, comme les messages. */}
        {matches(TOUCH) && hint}

        {!walking && <FloorPicker levels={property.levels} focus={focus} onPick={(index) => { setViewedRoom(null); openLevel(index); }} />}
        {walking && level && viewer && (
          <MiniMap
            level={level} here={here} walker={walker} onGo={(r) => goTo(r.id)}
            colorOf={(room) => viewer.surfaceOf({ target: 'wall', room, level: level.index })?.color ?? null}
          />
        )}
        <div className="milieu">
          {!matches(TOUCH) && hint}
          {placed && (
            <ItemBar
              name={placed.def.name} canRotate={canRotate} onRotate={rotate} onDuplicate={() => void duplicate()}
              onRemove={remove} onEdit={() => { editItem(); focusSoon('.fiche .nom'); }} onClose={letGo}
            />
          )}
          {walking && house.door && !placed && (
            <button className="ouvrir-porte" onClick={() => viewer?.toggleNearestDoor()} aria-label={doorAction}>
              <Icon name="door" size={26} /><span>{doorAction}</span><kbd aria-hidden="true">E</kbd>
            </button>
          )}
          <div className="quai">
            <Choice
              label="Façon de voir la maison" value={mode} onChange={changeMode}
              options={[{ value: 'orbit', label: 'D’en haut', icon: 'home' }, { value: 'walk', label: 'À pied', icon: 'walk' }]}
            />
            {!walking && <div className="vues">{views}</div>}
          </div>
        </div>
        {walking && matches(TOUCH) && viewer && <Joystick onMove={viewer.setMoveInput} />}
      </div>

      <Rail tab={tab} onTab={openTab} onEscape={() => { if (editing && placed) { letGo(); focusSoon('.volet h2'); } else openTab(null); }} ref={tools}>
        {viewer && tab === 'meubles' && (layout
          ? (
            <FurnitureTab
              layout={layout} data={data} plan={plan} edited={editing ? selected : null} room={rooms.find((r) => r.id === here) ?? null} say={say}
              furnished={furnished} onFurnished={showFurniture} onAdd={(def, point) => void add(def, point)}
              onPick={pickFromList} onPush={push} onBack={() => { letGo(); focusSoon('.volet h2'); }}
            />
          )
          : <p className="discret">Cette maison n’est pas encore meublée.</p>)}
        {viewer && tab === 'couleurs' && <PaintTab viewer={viewer} data={data} property={property} painting={painting} onPainting={showPlace} say={say} />}
        {layout && tab === 'ambiances' && (
          <AmbianceTab
            ambiances={layout.ambiances()} current={layout.ambiance} onPick={(id) => void layout.setAmbiance(id)}
            styles={layout.styles()} style={layout.style} onStyle={(id) => void layout.setStyle(id)}
          />
        )}
        {tab === 'lumiere' && (
          <LightTab value={moment} onChange={light} sun={sun} note={property.site?.note} lamps={lamps} onLamps={lightLamps} />
        )}
        {tab === 'bien' && <HouseTab data={data} property={property} onRoom={goTo} embedded={embedded}>{!walking && <div className="vues-telephone">{views}</div>}</HouseTab>}
      </Rail>

      {params.has('fps') && <FpsMeter />}
      <div className={`attente chargement${house.ready ? ' fini' : ''}`} role="status" aria-hidden={house.ready}>
        <div className="porte" />
        <p>On ouvre {nameOf(property)}…</p>
        {house.arriving !== null && <Progress share={house.arriving} />}
      </div>
    </main>
  );
}
