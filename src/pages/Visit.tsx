import { useEffect, useMemo, useRef, useState } from 'react';
import { HouseViewer, type NavMode, type ViewMode } from '../three/HouseViewer';
import { formatPrice } from '../data';
import { hashParams, href } from '../router';
import type { AppData, MaterialTarget, Preset, Property } from '../types';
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
      onSelectFurniture: setSelectedFurniture,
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
        // État partageable dans l'URL : #/bien/<id>?niveau=0&toit=0&meubles=0
        const q = hashParams();
        if (q.has('niveau')) { const n = Number(q.get('niveau')); setFocus(n); v.setFocusLevel(n); }
        if (q.get('toit') === '0') { setRoof(false); v.setRoofVisible(false); }
        if (q.get('meubles') === '0') { setFurnished(false); v.setFurnished(false); }
        setVariants({ ...defaultPreset.furnitureVariants });
        setPlants(defaultPreset.plants);
        setLevels(v.getLevelIndexes());
        setReady(true);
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

  const v = () => viewer.current;
  const furnitureDef = useMemo(() => data.furniture.items.find((f) => f.id === selectedFurniture), [data, selectedFurniture]);
  const materialsFor = (t: MaterialTarget) => data.materials.materials.filter((m) => m.target === t);

  const sameAgent = data.properties.properties.filter((p) => p.agentId === property.agentId && p.id !== property.id);
  const sameSector = data.properties.properties.filter((p) => p.sector === property.sector && p.agentId !== property.agentId && p.id !== property.id);
  const agent = data.properties.agents.find((a) => a.id === property.agentId);

  const walking = mode === 'walk';

  return (
    <div className="visit">
      <div ref={mount} className="canvas-host" />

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
        <button
          className={`pill${furnished ? ' on' : ''}`}
          onClick={() => { const n = !furnished; setFurnished(n); v()?.setFurnished(n); if (!n) setSelectedFurniture(null); }}
        >
          {furnished ? 'Meublée' : 'Vide'}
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
          {isTouch ? 'Glissez pour regarder · joystick pour avancer' : 'ZQSD / WASD ou flèches pour avancer · glissez la souris pour regarder · Maj pour courir · Échap pour quitter'}
        </div>
      )}
      {walking && isTouch && <Joystick onMove={(x, y) => v()?.setMoveInput(x, y)} />}

      {furnitureDef && (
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
          <div className="price-row">
            <span className="price">{furnitureDef.price !== null ? formatPrice(furnitureDef.price) : '—'}</span>
            <a className="btn primary small" href={furnitureDef.affiliateUrl} target="_blank" rel="sponsored noopener noreferrer">Voir le produit</a>
          </div>
          <small className="muted">Lien partenaire : nous pouvons percevoir une commission.</small>
        </aside>
      )}

      <aside className={`panel glass${panelOpen ? ' open' : ''}`} aria-hidden={!panelOpen}>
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
    </div>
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
