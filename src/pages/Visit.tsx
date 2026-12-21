import { useEffect, useMemo, useRef, useState } from 'react';
import { HouseViewer, type NavMode, type ViewMode } from '../three/HouseViewer';
import { formatPrice, loadLayout } from '../data';
import { hashParams, href } from '../router';
import type { AppData, AssetSource, FurnitureDef, Preset, Property, SurfaceTarget as MaterialTarget } from '../types';
import { Joystick } from '../ui/Joystick';
import { Section, Segmented, Swatch, Switch } from '../ui/controls';

interface Props {
  data: AppData;
  property: Property;
}

const isTouch = typeof window !== 'undefined' && window.matchMedia('(pointer: coarse)').matches;

export function Visit({ data, property }: Props) {
  const mount = useRef<HTMLDivElement>(null);
  const viewer = useRef<HouseViewer | null>(null);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [mode, setMode] = useState<NavMode>('orbit');
  const [view, setView] = useState<ViewMode>('model');
  const [furnished, setFurnished] = useState(true);
  const [plants, setPlants] = useState(true);
  const [roof, setRoof] = useState(true);
  const [levels, setLevels] = useState<number[]>([]);
  const [focus, setFocus] = useState<number | null>(null);
  const [panelOpen, setPanelOpen] = useState(() => window.innerWidth > 900);

  const defaultPreset = data.presets.presets.find((p) => p.id === data.presets.defaultPresetId) ?? data.presets.presets[0];
  const [presetId, setPresetId] = useState(defaultPreset.id);
  const firstOf = (t: MaterialTarget) => data.materials.materials.find((m) => m.target === t)?.id ?? '';
  const look = property.look ?? {};
  const [sel, setSel] = useState<Record<MaterialTarget, string>>({
    wall: look.wall ?? defaultPreset.wall.materialId,
    facade: look.facade ?? firstOf('facade'),
    floor: look.floor ?? defaultPreset.floor.materialId,
    roof: look.roof ?? firstOf('roof'),
  });
  const [wallColor, setWallColor] = useState<string | undefined>(look.wallColor ?? defaultPreset.wall.color);
  const [selectedFurniture, setSelectedFurniture] = useState<string | null>(null);
  const [selectedUid, setSelectedUid] = useState<string | null>(null);
  const [, setLayoutTick] = useState(0);
  const [hasLayout, setHasLayout] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [creditsOpen, setCreditsOpen] = useState(false);
  const [variants, setVariants] = useState<Record<string, string>>({});

  const applyPresetToUi = (p: Preset) => {
    setPresetId(p.id);
    setSel((s) => ({ ...s, wall: p.wall.materialId, floor: p.floor.materialId }));
    setWallColor(p.wall.color);
    setPlants(p.plants);
    setVariants((v) => ({ ...v, ...p.furnitureVariants }));
  };

  useEffect(() => {
    if (!mount.current) return;
    const v = new HouseViewer(mount.current, {
      onSelectFurniture: (id, uid) => { setSelectedFurniture(id); setSelectedUid(uid ?? null); },
      onLayoutChange: () => setLayoutTick((t) => t + 1),
      onModeChange: (m) => { setMode(m); if (m === 'walk') setPanelOpen(false); },
    });
    viewer.current = v;
    v.load(property.model, data)
      .then(() => {
        v.applyPreset(defaultPreset);
        // Aspect réel du bien (façade, toit, et intérieur actuel s'il est renseigné)
        v.setMaterial('facade', look.facade ?? firstOf('facade'), look.facadeColor);
        v.setMaterial('roof', look.roof ?? firstOf('roof'));
        if (look.wall) v.setMaterial('wall', look.wall, look.wallColor);
        if (look.floor) v.setMaterial('floor', look.floor);
        for (const [lv, id] of Object.entries(look.floorByLevel ?? {})) v.setLevelFloor(Number(lv), id);
        // État partageable dans l'URL : #/bien/<id>?niveau=0&toit=0&meubles=0
        const q = hashParams();
        if (q.has('niveau')) { const n = Number(q.get('niveau')); setFocus(n); v.setFocusLevel(n); }
        if (q.get('toit') === '0') { setRoof(false); v.setRoofVisible(false); }
        if (q.get('meubles') === '0') { setFurnished(false); v.setFurnished(false); }
        setVariants({ ...defaultPreset.furnitureVariants });
        setPlants(defaultPreset.plants);
        setLevels(v.getLevelIndexes());
        setReady(true);
        // Aménagement modifiable (meubles hors du .glb) : chargé après la maison pour ne pas retarder l'affichage.
        return loadLayout(property.id).then(async (layout) => {
          if (!layout || viewer.current !== v) return;
          await v.loadLayout(layout);
          setHasLayout(true);
          if (v.layout?.state.emptied) setFurnished(false);
          else if (q.get('meubles') === '0') v.setFurnished(false);
        });
      })
      .catch((e: Error) => setError(e.message));
    return () => {
      v.dispose();
      viewer.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [property.id]);

  // Exposé pour le débogage / les tests visuels : window.__viewer
  useEffect(() => {
    (window as unknown as { __viewer?: HouseViewer | null }).__viewer = viewer.current;
  });

  useEffect(() => {
    viewer.current?.setUiInset(panelOpen && window.innerWidth > 900 ? 352 : 0);
  }, [panelOpen, ready]);

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 2600);
    return () => clearTimeout(t);
  }, [toast]);

  const v = () => viewer.current;
  const layout = v()?.layout ?? null;
  const placed = selectedUid ? layout?.get(selectedUid) ?? null : null;
  const catalogDef = useMemo(() => data.furniture.items.find((f) => f.id === selectedFurniture), [data, selectedFurniture]);
  // Un meuble de l'aménagement peut avoir été remplacé : la fiche suit le modèle posé.
  const furnitureDef = placed?.def ?? catalogDef;
  const removed = layout ? layout.layout.items.filter((i) => layout.state.items[i.uid]?.removed) : [];
  const closeCard = () => { v()?.select(null); setSelectedFurniture(null); setSelectedUid(null); };
  const toggleEmpty = () => {
    const empty = furnished;
    setFurnished(!empty);
    if (empty) closeCard();
    void v()?.setEmptied(empty);
  };
  const materialsFor = (t: MaterialTarget) => data.materials.materials.filter((m) => m.target === t);

  const sameAgent = data.properties.properties.filter((p) => p.agentId === property.agentId && p.id !== property.id);
  const sameSector = data.properties.properties.filter((p) => p.sector === property.sector && p.agentId !== property.agentId && p.id !== property.id);
  const agent = data.properties.agents.find((a) => a.id === property.agentId);

  const walking = mode === 'walk';

  return (
    <div className="visit">
      <div ref={mount} className="canvas-host" />
      {hashParams().has('fps') && <FpsMeter />}

      {!ready && !error && <div className="center-screen overlay"><div className="spinner" aria-label="Chargement du modèle 3D" /></div>}
      {error && <div className="center-screen overlay">Modèle indisponible : {error}</div>}

      <header className="visit-top glass">
        <a className="back" href={href.listings} aria-label="Retour aux biens">‹</a>
        <div className="titles">
          <strong>{property.title}</strong>
          <span>{property.city} · {property.livingArea} m² · {property.rooms} pièces · {formatPrice(property.price)}</span>
        </div>
        <button className="icon-btn" onClick={() => setPanelOpen((o) => !o)} aria-label="Personnaliser" aria-expanded={panelOpen}>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"><path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/></svg>
        </button>
      </header>

      <div className="dock glass">
        <Segmented
          label="Mode de navigation"
          value={mode}
          options={[{ value: 'orbit', label: 'Maquette' }, { value: 'walk', label: 'Visite' }]}
          onChange={(m) => v()?.setMode(m)}
        />
        {!walking && (
          <Segmented
            label="Vue"
            value={view}
            options={[{ value: 'model', label: 'Normale' }, { value: 'exploded', label: 'Éclatée' }, { value: 'plan', label: 'Plan' }]}
            onChange={(x) => { setView(x); v()?.setView(x); }}
          />
        )}
        <button
          className={`pill${roof && focus === null ? ' on' : ''}`}
          disabled={walking || focus !== null}
          onClick={() => { const n = !roof; setRoof(n); v()?.setRoofVisible(n); }}
        >
          {roof ? 'Toit' : 'Sans toit'}
        </button>
        <button className="pill" onClick={toggleEmpty} title={furnished ? 'Retirer tous les meubles' : "Remettre l'aménagement d'origine"}>
          {furnished ? 'Vider' : 'Remeubler'}
        </button>
      </div>

      {!walking && levels.length > 0 && (
        <nav className="levels-bar glass" aria-label="Niveaux">
          <button className={focus === null ? 'on' : ''} onClick={() => { setFocus(null); v()?.setFocusLevel(null); }}>Tout</button>
          {[...levels].reverse().map((i) => (
            <button
              key={i}
              className={focus === i ? 'on' : ''}
              onClick={() => { setFocus(i); v()?.setFocusLevel(i); }}
              title="Affiche ce niveau et ceux du dessous, sans le toit"
            >
              {property.levels.find((l) => l.index === i)?.name ?? `Niveau ${i}`}
            </button>
          ))}
        </nav>
      )}

      {property.modelConfidence === 'approx' && !walking && (
        <div className="approx-note glass">Modèle approximatif, reconstitué sans plan coté.</div>
      )}

      {walking && (
        <div className="walk-hint glass">
          {isTouch ? 'Glissez pour regarder · joystick pour avancer · touchez une porte pour l\'ouvrir ou la fermer' : 'ZQSD / WASD ou flèches pour avancer · glissez la souris pour regarder · clic ou E sur une porte pour l\'ouvrir ou la fermer · Échap pour quitter'}
        </div>
      )}
      {walking && isTouch && <Joystick onMove={(x, y) => v()?.setMoveInput(x, y)} />}

      {toast && <div className="toast glass" role="status">{toast}</div>}

      {furnitureDef && placed && layout && (
        <aside className="furniture-card glass" aria-live="polite">
          <button className="close" onClick={closeCard} aria-label="Fermer">×</button>
          <small>{placed.item.label}{furnitureDef.style ? ` · ${layout.styles().find((s) => s.id === furnitureDef.style)?.name ?? furnitureDef.style}` : ''}</small>
          <h4>{furnitureDef.name}</h4>
          <p className="muted">
            {(placed.half[0] * 200).toFixed(0)} × {(placed.half[1] * 200).toFixed(0)} cm au sol
            {furnitureDef.refUrl && <> · cotes d'après <a href={furnitureDef.refUrl} target="_blank" rel="noopener noreferrer">{furnitureDef.refName}</a></>}
          </p>
          <div className="card-actions">
            <button className="act" onClick={() => { if (!v()?.layout?.rotate(placed.uid, 90)) setToast('Pas la place de le tourner ici'); }} aria-label="Pivoter de 90 degrés à gauche">↺ 90°</button>
            <button className="act" onClick={() => { if (!v()?.layout?.rotate(placed.uid, -15)) setToast('Pas la place de le tourner ici'); }} aria-label="Pivoter de 15 degrés à droite">↻ 15°</button>
            <button className="act" onClick={() => void v()?.layout?.reset(placed.uid)}>Réinitialiser</button>
            <button className="act danger" onClick={() => { v()?.layout?.remove(placed.uid); closeCard(); }}>Retirer</button>
          </div>
          <p className="muted hint">{isTouch ? 'Faites glisser le meuble pour le déplacer.' : 'Glissez le meuble à la souris pour le déplacer.'}</p>
          {furnitureDef.variants.length > 1 && (
            <div className="swatches">
              {furnitureDef.variants.map((vr) => (
                <Swatch
                  key={vr.id}
                  color={vr.color}
                  label={vr.name}
                  selected={(layout.state.items[placed.uid]?.variant ?? furnitureDef.defaultVariant) === vr.id}
                  onClick={() => v()?.layout?.setVariant(placed.uid, vr.id)}
                />
              ))}
            </div>
          )}
          <small className="label">Remplacer par</small>
          <div className="alternatives">
            {layout.alternatives(placed.uid).map((alt) => (
              <AltButton key={alt.id} def={alt} current={alt.id === furnitureDef.id} styleName={layout.styles().find((s) => s.id === alt.style)?.name} onPick={() => void v()?.layout?.replace(placed.uid, alt.id)} />
            ))}
          </div>
        </aside>
      )}

      {furnitureDef && !placed && (
        <aside className="furniture-card glass" aria-live="polite">
          <button className="close" onClick={() => { v()?.select(null); setSelectedFurniture(null); }} aria-label="Fermer">×</button>
          <small>{furnitureDef.brand}</small>
          <h4>{furnitureDef.name}</h4>
          <p className="muted">
            {furnitureDef.dimensions.map((d) => Math.round(d * 100)).join(' × ')} cm (l × h × p)
          </p>
          <div className="swatches">
            {furnitureDef.variants.map((vr) => (
              <Swatch
                key={vr.id}
                color={vr.color}
                label={vr.name}
                selected={(variants[furnitureDef.id] ?? furnitureDef.defaultVariant) === vr.id}
                onClick={() => { setVariants((s) => ({ ...s, [furnitureDef.id]: vr.id })); v()?.setFurnitureVariant(furnitureDef.id, vr.id); }}
              />
            ))}
          </div>
          {furnitureDef.affiliateUrl && (
            <>
              <div className="price-row">
                <span className="price">{furnitureDef.price !== null ? formatPrice(furnitureDef.price) : '—'}</span>
                <a className="btn primary small" href={furnitureDef.affiliateUrl} target="_blank" rel="sponsored noopener noreferrer">Voir le produit</a>
              </div>
              <small className="muted">Lien partenaire : nous pouvons percevoir une commission.</small>
            </>
          )}
        </aside>
      )}

      <aside className={`panel glass${panelOpen ? ' open' : ''}`} aria-hidden={!panelOpen}>
        {hasLayout && layout && (
          <Section title={`Mobilier · ${layout.layout.zone}`}>
            <div className="presets">
              {layout.styles().map((st) => (
                <button
                  key={st.id}
                  className={`preset${st.id === layout.state.style ? ' on' : ''}`}
                  onClick={() => { setFurnished(true); v()?.setFurnished(true); void layout.setStyle(st.id); }}
                >
                  <span className="dots">{st.swatch.map((c) => <i key={c} style={{ background: c }} />)}</span>
                  <b>{st.name}</b>
                  <small>{st.tagline}</small>
                </button>
              ))}
            </div>
            <p className="muted">Touchez un meuble pour le retirer, le remplacer, le tourner ou le déplacer.</p>
            {removed.length > 0 && furnished && (
              <ul className="removed">
                {removed.map((i) => (
                  <li key={i.uid}><span>{i.label}</span><button className="act" onClick={() => layout.restore(i.uid)}>Remettre</button></li>
                ))}
              </ul>
            )}
            <button className="act wide" onClick={toggleEmpty}>{furnished ? 'Vider la maison' : "Remeubler (aménagement d'origine)"}</button>
          </Section>
        )}
        <Section title="Ambiance">
          <div className="presets">
            {data.presets.presets.map((p) => (
              <button
                key={p.id}
                className={`preset${p.id === presetId ? ' on' : ''}`}
                onClick={() => {
                  applyPresetToUi(p);
                  v()?.applyPreset(p);
                }}
              >
                <span className="dots">{p.swatch.map((c) => <i key={c} style={{ background: c }} />)}</span>
                <b>{p.name}</b>
                <small>{p.tagline}</small>
              </button>
            ))}
          </div>
          <Switch label="Plantes" checked={plants} onChange={(x) => { setPlants(x); v()?.setPlants(x); }} disabled={!furnished} />
        </Section>

        <Section title="Façade">
          <MaterialPicker items={materialsFor('facade')} value={sel.facade} onPick={(m) => { setSel((s) => ({ ...s, facade: m.id })); v()?.setMaterial('facade', m.id); }} />
          <p className="muted">Les ambiances ne changent que l'intérieur : la façade et le toit restent ceux du bien.</p>
        </Section>

        <Section title="Murs intérieurs">
          {data.materials.wallPalettes.map((pal) => (
            <div key={pal.id} className="palette">
              <small>{pal.name}</small>
              <div className="swatches">
                {pal.colors.map((c) => (
                  <Swatch
                    key={c.hex}
                    color={c.hex}
                    label={c.name}
                    selected={sel.wall.startsWith('wall-plain') && wallColor === c.hex}
                    onClick={() => {
                      const id = sel.wall.startsWith('wall-plain') ? sel.wall : 'wall-plain-white';
                      setSel((s) => ({ ...s, wall: id }));
                      setWallColor(c.hex);
                      v()?.setMaterial('wall', id, c.hex);
                    }}
                  />
                ))}
              </div>
            </div>
          ))}
          <MaterialPicker
            items={materialsFor('wall')}
            value={sel.wall}
            onPick={(m) => { setSel((s) => ({ ...s, wall: m.id })); setWallColor(undefined); v()?.setMaterial('wall', m.id); }}
          />
        </Section>

        <Section title="Sols">
          <MaterialPicker items={materialsFor('floor')} value={sel.floor} onPick={(m) => { setSel((s) => ({ ...s, floor: m.id })); v()?.setMaterial('floor', m.id); }} />
        </Section>

        {property.site && (
          <Section title="Soleil">
            <SunControls site={property.site} viewer={v} ready={ready} />
          </Section>
        )}

        <Section title="Toiture">
          <MaterialPicker items={materialsFor('roof')} value={sel.roof} onPick={(m) => { setSel((s) => ({ ...s, roof: m.id })); v()?.setMaterial('roof', m.id); }} />
          <Switch label="Afficher le toit" checked={roof} onChange={(x) => { setRoof(x); v()?.setRoofVisible(x); }} />
        </Section>

        <Section title="Le bien">
          <dl className="facts">
            <div><dt>Surface</dt><dd>{property.livingArea} m²</dd></div>
            <div><dt>Terrain</dt><dd>{property.landArea ? `${property.landArea} m²` : '—'}</dd></div>
            <div><dt>Chambres</dt><dd>{property.bedrooms}</dd></div>
            <div><dt>Salles d'eau</dt><dd>{property.bathrooms}</dd></div>
          </dl>
          {property.levels.map((l) => (
            <details key={l.index}>
              <summary>{l.name} · {l.area} m²</summary>
              <ul className="rooms">
                {l.rooms.map((r) => (
                  <li key={r.id}><span>{r.name}</span><span>{r.area.toFixed(1)} m² · {r.volume.toFixed(0)} m³</span></li>
                ))}
              </ul>
            </details>
          ))}
          <p className="muted">Surfaces et volumes indicatifs, calculés depuis le modèle 3D.</p>
          <button className="act wide" onClick={() => setCreditsOpen(true)}>Crédits des modèles et textures</button>
        </Section>

        {(sameAgent.length > 0 || sameSector.length > 0) && (
          <Section title={agent ? `Autres biens · ${agent.name}` : 'Autres biens'}>
            {[...sameAgent, ...sameSector].map((p) => (
              <a key={p.id} className="mini-listing" href={href.visit(p.id)}>
                <b>{p.title}</b>
                <span>{p.city} · {p.livingArea} m² · {formatPrice(p.price)}</span>
                {p.status === 'soon' && <em>Visite 3D bientôt</em>}
              </a>
            ))}
          </Section>
        )}
      </aside>

      {creditsOpen && <Credits data={data} onClose={() => setCreditsOpen(false)} />}
    </div>
  );
}

function AltButton(props: { def: FurnitureDef; current: boolean; styleName?: string; onPick: () => void }) {
  const { def } = props;
  const BASE = import.meta.env.BASE_URL;
  return (
    <button className={`alt${props.current ? ' on' : ''}`} onClick={props.onPick} disabled={props.current} title={def.name} aria-label={`${def.name}${props.styleName ? `, style ${props.styleName}` : ''}`}>
      {def.thumb ? <img src={`${BASE}models/furniture/thumbs/${def.thumb}`} alt="" loading="lazy" width="64" height="64" /> : <i style={{ background: def.variants[0]?.color ?? '#ccc' }} />}
      <span>{props.styleName ?? def.name}</span>
    </button>
  );
}

/** Crédits obligatoires (CC-BY) et remerciements (CC0) des assets tiers. */
function Credits(props: { data: AppData; onClose: () => void }) {
  const rows: { what: string; src: AssetSource }[] = [];
  const seen = new Set<string>();
  for (const f of props.data.furniture.items)
    if (f.source && !seen.has(f.source.url)) { seen.add(f.source.url); rows.push({ what: f.name, src: f.source }); }
  for (const m of props.data.materials.materials)
    if (m.source && !seen.has(m.source.url)) { seen.add(m.source.url); rows.push({ what: `Texture · ${m.name}`, src: m.source }); }
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { ref.current?.showModal(); }, []);
  return (
    <dialog ref={ref} className="credits glass" onClose={props.onClose} aria-labelledby="credits-title">
      <h3 id="credits-title">Crédits</h3>
      <p className="muted">
        Modèles 3D et textures tiers utilisés dans la visite. Les meubles « Modèle maison » sont générés par le site.
        Les liens IKEA ne servent que de référence de dimensions et de style.
      </p>
      <ul>
        {rows.map(({ what, src }) => (
          <li key={src.url}>
            <b>{what}</b>
            <span>
              <a href={src.url} target="_blank" rel="noopener noreferrer">{src.provider}</a> · {src.author} · {src.license === 'CC0-1.0' ? 'CC0 (domaine public)' : src.license}
            </span>
          </li>
        ))}
      </ul>
      <form method="dialog"><button className="btn primary small">Fermer</button></form>
    </dialog>
  );
}

function MaterialPicker(props: { items: import('../types').MaterialDef[]; value: string; onPick: (m: import('../types').MaterialDef) => void }) {
  return (
    <div className="materials">
      {props.items.map((m) => (
        <button key={m.id} className={`material${m.id === props.value ? ' on' : ''}`} onClick={() => props.onPick(m)}>
          <i style={{ background: m.color }} />
          <span>{m.name}</span>
        </button>
      ))}
    </div>
  );
}

/** Compteur d'images/s (moyenne glissante sur 1 s), affiché avec `?fps` dans l'URL : mesure sur un vrai téléphone. */
function FpsMeter() {
  const [fps, setFps] = useState(0);
  useEffect(() => {
    let raf = 0, n = 0, t0 = performance.now();
    const tick = (t: number) => {
      n++;
      if (t - t0 >= 1000) { setFps(Math.round((n * 1000) / (t - t0))); n = 0; t0 = t; }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, []);
  return <div className="fps-meter glass" aria-hidden="true">{fps} img/s</div>;
}


const SEASONS = [
  { label: 'Hiver', month: 11, day: 21 },
  { label: 'Mi-saison', month: 2, day: 21 },
  { label: 'Été', month: 5, day: 21 },
];

/** Soleil réel selon la saison et l'heure (heure légale du navigateur), maison orientée d'après l'annonce. */
function SunControls({ site, viewer, ready }: { site: NonNullable<Property['site']>; viewer: () => HouseViewer | null; ready: boolean }) {
  const [season, setSeason] = useState(2);
  const [hour, setHour] = useState(15);
  const [info, setInfo] = useState<{ altitude: number; azimuth: number } | null>(null);
  useEffect(() => {
    const s = SEASONS[season];
    const d = new Date(new Date().getFullYear(), s.month, s.day, Math.floor(hour), Math.round((hour % 1) * 60));
    const r = viewer()?.setSun(d, site);
    if (r) setInfo(r);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [season, hour, site, ready]);
  const hh = `${Math.floor(hour)} h ${String(Math.round((hour % 1) * 60)).padStart(2, '0')}`;
  return (
    <div className="sun-controls">
      <div className="segmented">
        {SEASONS.map((s, i) => (
          <button key={s.label} className={i === season ? 'on' : ''} onClick={() => setSeason(i)}>{s.label}</button>
        ))}
      </div>
      <label className="sun-hour">
        <span>{hh}</span>
        <input type="range" min={6} max={21.5} step={0.25} value={hour} onChange={(e) => setHour(Number(e.target.value))} aria-label="Heure" />
      </label>
      <p className="hint">
        {info && info.altitude <= 0 ? 'Soleil couché.' : info ? `Soleil à ${Math.round(info.altitude)}° de hauteur, ${compass(info.azimuth)}.` : ''}
        {site.note ? ` ${site.note}` : ''}
      </p>
    </div>
  );
}

function compass(az: number) {
  const names = ['au nord', 'au nord-est', 'à l\'est', 'au sud-est', 'au sud', 'au sud-ouest', 'à l\'ouest', 'au nord-ouest'];
  return names[Math.round(az / 45) % 8];
}
