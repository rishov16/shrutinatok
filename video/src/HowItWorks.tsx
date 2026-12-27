// "How it works" explainer (rendered as a GIF for the README), in Shruti Natok's Sarvam-styled look:
// one moment of Tagore's "Postmaster" followed through the pipeline: the original text → the plan
// → the script with acting marks → casting (Gemini listens and calls voices back) → sound,
// voices and mix, checked by ear → the finished audio drama.
import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import edl from '../public/edl.json';
import {Scene} from './DramaVideo';
import {C, Card, DotGrid, Eyebrow, FONT, Pill, POWERED, ROLE, Sparkle, SunHalo} from './brand';

export const HOW_SECONDS = 27;
const STAGES = [
	{key: 'original', en: 'Original', from: 0, to: 4.2},
	{key: 'plan', en: 'Plan', from: 4.2, to: 8.2},
	{key: 'script', en: 'Script + acting', from: 8.2, to: 12.8},
	{key: 'auditions', en: 'Casting', from: 12.8, to: 18.4},
	{key: 'voices', en: 'Sound + mix', from: 18.4, to: 22.8},
	{key: 'drama', en: 'Audio drama', from: 22.8, to: HOW_SECONDS},
];
const ease = Easing.bezier(0.2, 0, 0, 1);
const Z = 1.28;
const bn = FONT.bn, bnTitle = FONT.bnDisplay;

const appear = (t: number, at: number, d = 0.45) =>
	interpolate(t, [at, at + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
const span = (t: number, a: number, b: number, d = 0.4) =>
	interpolate(t, [a, a + d, b - d, b], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

// Sarvam-style product tabs across the top.
const Tabs: React.FC<{t: number}> = ({t}) => {
	const o = 1 - appear(t, STAGES[5].from + 0.2, 0.6) * 0.0;
	return (
		<div style={{position: 'absolute', top: 44, left: 0, right: 0, display: 'flex', justifyContent: 'center', gap: 12, zIndex: 5, opacity: o}}>
			{STAGES.map((s, i) => {
				const active = t >= s.from && t < s.to;
				const done = t >= s.to;
				return (
					<Pill key={s.key} active={active} dark={false} size={27}
						style={{opacity: active ? 1 : done ? 0.85 : 0.6, color: active ? C.indigo800 : done ? C.ink2 : C.muted}}>
						<span style={{fontFamily: FONT.mono, fontSize: 20, color: active ? C.indigo800 : C.muted}}>{String(i + 1).padStart(2, '0')}</span>
						{s.en}
					</Pill>
				);
			})}
		</div>
	);
};

const Panel: React.FC<{children: React.ReactNode; o: number; eyebrow: string; title: string}> = ({children, o, eyebrow, title}) => (
	// zoom: the GIF is shown at 864 px wide, so everything on a panel is drawn about a third larger
	<div style={{position: 'absolute', top: 150 / Z, left: 110 / Z, width: 1700 / Z, zoom: Z, opacity: o, transform: `translateY(${(1 - o) * 12}px)`}}>
		<Eyebrow>{eyebrow}</Eyebrow>
		<div style={{fontFamily: FONT.display, fontSize: 54, fontWeight: 400, letterSpacing: '-0.025em', color: C.ink, margin: '8px 0 30px'}}>{title}</div>
		{children}
	</div>
);

// ---------- 1. the original ----------
const Original: React.FC<{t: number}> = ({t}) => {
	const hl = appear(t, 1.5, 0.6);
	const mark = {background: `rgba(249,115,12,${0.2 * hl})`, boxShadow: `inset 0 -3px 0 rgba(249,115,12,${0.8 * hl})`, borderRadius: 6, padding: '0 6px'};
	return (
		<Panel o={span(t, STAGES[0].from, STAGES[0].to)} eyebrow="Rabindranath Tagore · Postmaster" title="Any Bengali story, as it was written">
			<Card style={{padding: '40px 48px'}}>
				<div style={{fontFamily: bn, fontSize: 38, lineHeight: 1.65, color: C.ink2}}>
					সন্ধ্যার সময় যখন গ্রামের গোয়ালঘর হইতে ধূম কুণ্ডলায়িত হইয়া উঠিত, ঝোপে ঝোপে ঝিল্লি ডাকিত… তখন ঘরের কোণে একটি ক্ষীণশিখা
					প্রদীপ জ্বালিয়া পোস্ট্‌মাস্টার ডাকিতেন— <span style={mark}>‘রতন’।</span>{' '}
					রতন দ্বারে বসিয়া এই ডাকের জন্য অপেক্ষা করিয়া থাকিত… বলিত, <span style={mark}>“কী গা বাবু, কেন ডাকছ।”</span>
				</div>
			</Card>
		</Panel>
	);
};

// ---------- 2. the plan ----------
const ROLES = [
	{id: 'narrator', bn: 'কথক', en: 'Narrator', note: 'outside the story; steady'},
	{id: 'postmaster', bn: 'পোস্টমাস্টার', en: 'The Postmaster', note: 'young, lonely, from Calcutta'},
	{id: 'ratan', bn: 'রতন', en: 'Ratan', note: 'an orphan girl of twelve'},
];
const SCENES = ['প্রবাসীর সন্ধ্যা', 'রতনের গল্প', 'অসুখ', 'বিদায়', 'নৌকা'];
const Plan: React.FC<{t: number}> = ({t}) => (
	<Panel o={span(t, STAGES[1].from, STAGES[1].to)} eyebrow="Sarvam 105B reads the whole story" title="Episodes, scenes and characters, sized to your length">
		<div style={{display: 'flex', gap: 26}}>
			{ROLES.map((c, i) => {
				const a = appear(t, STAGES[1].from + 0.3 + i * 0.35);
				return (
					<Card key={c.id} style={{flex: 1, padding: '30px 34px', opacity: a, transform: `translateY(${(1 - a) * 20}px)`}}>
						<div style={{width: 14, height: 14, borderRadius: 7, background: ROLE[c.id], marginBottom: 16}} />
						<div style={{fontFamily: bnTitle, fontSize: 48, fontWeight: 500, color: C.ink}}>{c.bn}</div>
						<div style={{fontFamily: FONT.body, fontSize: 26, color: C.muted, marginTop: 4}}>{c.en} · {c.note}</div>
					</Card>
				);
			})}
		</div>
		<div style={{display: 'flex', gap: 12, marginTop: 34, alignItems: 'center'}}>
			<span style={{fontFamily: FONT.mono, fontSize: 20, color: C.muted, marginRight: 8}}>EPISODE 1</span>
			{SCENES.map((s, i) => (
				<Pill key={s} active={i === 0} size={24} style={{opacity: appear(t, STAGES[1].from + 1.4 + i * 0.2)}}>
					<span style={{fontFamily: bnTitle}}>{i + 1}. {s}</span>
				</Pill>
			))}
		</div>
	</Panel>
);

// ---------- 3. the auditions ----------
type Take = {label: string; fit: number; at: number; callback?: string; cast?: boolean};
const TAKES: Record<string, Take[]> = {
	narrator: [{label: 'Bimal', fit: 9, at: 0.6, cast: true}, {label: 'Arnab −0.12', fit: 6, at: 0.8}],
	postmaster: [{label: 'Arnab', fit: 6, at: 0.7}, {label: 'Bimal +0.05', fit: 5, at: 0.9},
		{label: 'Arnab −0.18', fit: 9, at: 2.6, callback: 'a touch deeper, less hurried', cast: true}],
	ratan: [{label: 'Roopa +0.15', fit: 9, at: 0.8, cast: true}, {label: 'Roopa +0.08', fit: 7, at: 1.0}],
};
const Wave: React.FC<{color: string; on: number; seed: number}> = ({color, on, seed}) => (
	<svg width="120" height="34" viewBox="0 0 120 34">
		{Array.from({length: 20}).map((_, i) => {
			const h = 6 + Math.abs(Math.sin(i * 1.7 + seed)) * 24;
			return <rect key={i} x={i * 6} y={17 - h / 2} width="3.2" height={h} rx="1.6" fill={color} opacity={0.25 + 0.75 * on} />;
		})}
	</svg>
);
const Auditions: React.FC<{t: number}> = ({t}) => {
	const t0 = STAGES[3].from;
	const scored = appear(t, t0 + 1.6);
	const castAt = t0 + 3.6;
	return (
		<Panel o={span(t, STAGES[3].from, STAGES[3].to)} eyebrow="Behind the scenes · once per story"
			title="Gemini listens, then calls voices back">
			<div style={{display: 'flex', gap: 24}}>
				{ROLES.map((r) => (
					<Card key={r.id} style={{flex: 1, padding: '26px 28px'}}>
						<div style={{display: 'flex', alignItems: 'center', gap: 12, marginBottom: 14}}>
							<div style={{width: 12, height: 12, borderRadius: 6, background: ROLE[r.id]}} />
							<div style={{fontFamily: bnTitle, fontSize: 34, fontWeight: 500, color: C.ink}}>{r.bn}</div>
						</div>
						{TAKES[r.id].map((k, i) => {
							const a = appear(t, t0 + k.at);
							const isCast = k.cast && t >= castAt;
							return (
								<div key={i} style={{opacity: a, transform: `translateY(${(1 - a) * 12}px)`, marginTop: 12}}>
									{k.callback ? (
										<div style={{display: 'flex', alignItems: 'center', gap: 8, fontFamily: FONT.body, fontSize: 19, color: C.indigo800, marginBottom: 6}}>
											<Sparkle size={16} color={C.indigo500} /> callback · “{k.callback}”
										</div>
									) : null}
									<div style={{display: 'flex', alignItems: 'center', gap: 14, padding: '12px 16px', borderRadius: 18,
										background: isCast ? C.indigo50 : C.surface2, border: `1px solid ${isCast ? C.indigo300 : C.line}`}}>
										<Wave color={ROLE[r.id]} on={a} seed={i * 3 + r.id.length} />
										<div style={{flex: 1, fontFamily: FONT.body, fontSize: 22, color: C.ink2}}>{k.label}</div>
										<div style={{fontFamily: FONT.mono, fontSize: 20, color: k.fit >= 8 ? C.indigo800 : C.muted,
											opacity: k.callback ? appear(t, t0 + k.at + 0.5) : scored}}>{k.fit}/10</div>
									</div>
									{isCast ? <div style={{fontFamily: FONT.mono, fontSize: 17, color: C.indigo800, marginTop: 6, letterSpacing: '0.1em'}}>CAST</div> : null}
								</div>
							);
						})}
					</Card>
				))}
			</div>
			<div style={{fontFamily: FONT.body, fontSize: 24, color: C.muted, marginTop: 26, opacity: appear(t, castAt)}}>
				One voice per role · the narrator never shares a voice · pitch, pace and expressiveness carried into every line
			</div>
		</Panel>
	);
};

// ---------- 4. the script ----------
const LINES = [
	{who: 'postmaster', marks: 'tender · pause 300', note: 'gentle call across the dusk', text: 'রতন!'},
	{who: 'ratan', marks: 'distant · restrained', note: 'calling back from the courtyard', text: 'কী গা বাবু, কেন ডাকছ?'},
	{who: 'postmaster', marks: 'tender · measured', note: 'idle, affectionate question', text: 'তুই কী করছিস?'},
];
const Script: React.FC<{t: number}> = ({t}) => (
	<Panel o={span(t, STAGES[2].from, STAGES[2].to)} eyebrow="Written and directed in one pass · Sarvam 105B, reasoning on"
		title="A script in spoken Bengali, with acting marks">
		<Card style={{padding: '18px 40px'}}>
			{LINES.map((l, i) => {
				const a = appear(t, STAGES[2].from + 0.3 + i * 0.7);
				const name = ROLES.find((c) => c.id === l.who)!.bn;
				return (
					<div key={i} style={{opacity: a, transform: `translateX(${(1 - a) * -20}px)`, padding: '20px 0',
						borderTop: i ? `1px solid ${C.line}` : 'none', display: 'flex', gap: 28, alignItems: 'baseline'}}>
						<div style={{width: 250, display: 'flex', alignItems: 'center', gap: 10}}>
							<div style={{width: 12, height: 12, borderRadius: 6, background: ROLE[l.who]}} />
							<span style={{fontFamily: bnTitle, fontSize: 32, fontWeight: 500, color: C.ink}}>{name}</span>
						</div>
						<div style={{flex: 1}}>
							<div style={{fontFamily: bn, fontSize: 42, color: C.ink, lineHeight: 1.3}}>{l.text}</div>
							<div style={{fontFamily: FONT.mono, fontSize: 19, color: C.indigo800, marginTop: 6}}>{l.marks} · “{l.note}”</div>
						</div>
					</div>
				);
			})}
		</Card>
	</Panel>
);

// ---------- 5. voices and mix (from the real edit decision list) ----------
const Mix: React.FC<{t: number}> = ({t}) => {
	const firstDialogue = (edl.voices as any[]).find((v) => v.speaker && v.speaker !== 'narrator');
	const w0 = Math.max(0, (firstDialogue?.start ?? 0) - 9);
	const len = Math.min(30, edl.duration - w0);
	const W = 1380, L0 = 260;
	const x = (s: number) => L0 + ((s - w0) / len) * W;
	const play = interpolate(t, [STAGES[4].from + 0.5, STAGES[4].to - 0.4], [w0, w0 + len], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
	const lanes = [{label: 'কথক', id: 'narrator', y: 20}, {label: 'পোস্টমাস্টার', id: 'postmaster', y: 100}, {label: 'রতন', id: 'ratan', y: 180}];
	const speech = (edl.speech as [number, number][]).filter(([a, b]) => b > w0 && a < w0 + len);
	const duck = (s: number) => (speech.some(([a, b]) => s >= a - 0.2 && s <= b + 0.3) ? 0.3 : 1);
	let path = '';
	for (let s = w0; s <= w0 + len; s += len / 300) path += `${path ? 'L' : 'M'}${x(s).toFixed(1)},${(380 - 60 * duck(s)).toFixed(1)}`;
	return (
		<Panel o={span(t, STAGES[4].from, STAGES[4].to)} eyebrow="Sound director · Bulbul voices · Remotion edit · final check by ear"
			title="Sound designed by ear, mixed, then checked by ear">
			<Card style={{padding: '30px 36px'}}>
				<svg viewBox="0 0 1680 470" style={{width: '100%'}}>
					{lanes.map((ln) => (
						<g key={ln.id}>
							<text x="0" y={ln.y + 42} fontFamily={bnTitle} fontSize="32" fill={C.ink}>{ln.label}</text>
							<line x1={L0} x2={L0 + W} y1={ln.y + 30} y2={ln.y + 30} stroke={C.line} strokeWidth="2" />
							{(edl.voices as any[]).filter((v) => v.speaker === ln.id && v.start + v.dur > w0 && v.start < w0 + len).map((v, i) => (
								<rect key={i} x={Math.max(L0, x(v.start))} y={ln.y + 8}
									width={Math.max(6, Math.min(L0 + W, x(v.start + v.dur)) - Math.max(L0, x(v.start)))} height="44" rx="22"
									fill={ROLE[ln.id]} opacity={play >= v.start ? 1 : 0.2} />
							))}
						</g>
					))}
					<text x="0" y="362" fontFamily={FONT.mono} fontSize="24" fill={C.muted}>MUSIC</text>
					<path d={path} fill="none" stroke={C.sun} strokeWidth="5" strokeLinecap="round" />
					<text x="0" y="440" fontFamily={FONT.mono} fontSize="24" fill={C.muted}>ROOM</text>
					<rect x={L0} y="416" width={W} height="24" rx="12" fill={C.indigo100} />
					<line x1={x(play)} x2={x(play)} y1="0" y2="460" stroke={C.ink} strokeWidth="3" />
				</svg>
			</Card>
		</Panel>
	);
};

// ---------- 6. the drama ----------
const Drama: React.FC<{t: number}> = ({t}) => {
	const o = interpolate(t, [STAGES[5].from, STAGES[5].from + 0.6], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
	const cap = appear(t, STAGES[5].from + 0.9);
	return (
		<AbsoluteFill style={{opacity: o}}>
			<Scene t={t} total={HOW_SECONDS} flame={0.55 + 0.35 * Math.abs(Math.sin(t * 2.3))} />
			<div style={{position: 'absolute', left: '12%', right: '12%', bottom: 80, opacity: cap, transform: `translateY(${(1 - cap) * 14}px)`,
				background: 'rgba(252,252,252,0.95)', border: `1px solid ${C.line}`, borderRadius: 28, padding: '24px 36px',
				boxShadow: '0 18px 60px rgba(13,13,82,0.35)'}}>
				<div style={{display: 'flex', alignItems: 'center', gap: 12, fontFamily: bnTitle, fontWeight: 500, fontSize: 30, color: ROLE.ratan}}>
					<div style={{width: 12, height: 12, borderRadius: 6, background: ROLE.ratan}} />রতন · দূর থেকে
				</div>
				<div style={{fontFamily: bn, fontSize: 46, color: C.ink}}>কী গা বাবু, কেন ডাকছ?</div>
			</div>
			<div style={{position: 'absolute', top: 150, right: 110, opacity: cap}}><Pill size={24}>Shruti Natok · {POWERED}</Pill></div>
		</AbsoluteFill>
	);
};

export const HowItWorks: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	return (
		<AbsoluteFill style={{background: C.surface, overflow: 'hidden'}}>
			<DotGrid opacity={0.7} />
			<SunHalo x="50%" y={-330} size={1250} opacity={0.9} />
			<Original t={t} />
			<Plan t={t} />
			<Auditions t={t} />
			<Script t={t} />
			<Mix t={t} />
			<Drama t={t} />
			<Tabs t={t} />
		</AbsoluteFill>
	);
};
