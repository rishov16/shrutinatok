// Experiment: a director's cut of one scene. The scene was written and directed by hand (no GLM), voiced
// by Sarvam Bulbul and edited in Remotion; this composition is its picture, shot by shot. Shots are cued
// to the script's lines (L1, L2…), read from the edit decision list, so the picture follows the actors.
import React from 'react';
import {AbsoluteFill, CalculateMetadataFunction, Easing, interpolate, random, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {z} from 'zod';
import {Tracks} from './studio/Tracks';
import {Scene} from './DramaVideo';
import {C, Eyebrow, FONT, Pill, POWERED, ROLE, Ripple, SunHalo} from './brand';

export const cutSchema = z.object({edlPath: z.string(), edl: z.any().optional()});
type Props = z.infer<typeof cutSchema>;
const TAIL = 5; // seconds of end card after the sound

export const calculateCutMetadata: CalculateMetadataFunction<Props> = async ({props}) => {
	const edl = await (await fetch(staticFile(props.edlPath))).json();
	return {props: {...props, edl}, durationInFrames: Math.ceil((edl.duration + TAIL) * edl.fps), fps: edl.fps};
};

const ease = Easing.bezier(0.4, 0, 0.2, 1);
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

// ---------- the director's shot list: which picture plays from which line ----------
type Shot = 'village' | 'room' | 'memory' | 'home';
const SHOTS: {from: number; shot: Shot}[] = [
	{from: 0, shot: 'village'},   // the title, then the village by day; dusk falls at L6, the lamp is lit at L9
	{from: 10, shot: 'room'},     // "রতন… রতন!": inside, by the lamp
	{from: 21, shot: 'memory'},   // the little brother, the broken branch, the pretend fishing
	{from: 22, shot: 'room'},
	{from: 24, shot: 'home'},     // his mother lighting the evening lamp, far away
	{from: 25, shot: 'room'},
];

type Line = {n: number; speaker: string; name: string; text: string; start: number; end: number};

function linesOf(edl: any): Line[] {
	const out: Line[] = [];
	for (const v of edl.voices as any[]) {
		if (!v.text) continue;
		if (!v.phrase || !out.length) {
			out.push({n: out.length + 1, speaker: v.speaker, name: v.name, text: v.text, start: v.start, end: v.start + v.dur});
		} else {
			const l = out[out.length - 1];
			l.text += ' ' + v.text;
			l.end = v.start + v.dur;
		}
	}
	return out;
}

const at = (lines: Line[], n: number) => (n <= 0 ? 0 : lines[Math.min(n, lines.length) - 1].start);

// ---------- shots ----------
const Village: React.FC<{t: number; lines: Line[]}> = ({t, lines}) => {
	const duskFrom = at(lines, 6) - 2, duskTo = at(lines, 9);
	const dusk = interpolate(t, [duskFrom, duskTo], [0, 1], {...clamp, easing: ease});
	const lampAt = at(lines, 9) - 1.2;
	const flame = interpolate(t, [lampAt, lampAt + 1.5], [0, 0.6], clamp) + 0.25 * Math.abs(Math.sin(t * 2.1)) * (t > lampAt ? 1 : 0);
	// push in towards the hut once the lamp is lit
	const push = interpolate(t, [lampAt, at(lines, 10)], [0, 1], {...clamp, easing: ease});
	const smoke = interpolate(t, [at(lines, 7) - 1, at(lines, 7) + 2], [0, 1], clamp);
	return (
		<AbsoluteFill style={{transform: `scale(${1 + 0.55 * push})`, transformOrigin: '35% 47%'}}>
			<Scene t={t} total={80} flame={flame} />
			{/* daylight wash: the same village before the evening */}
			<AbsoluteFill style={{opacity: (1 - dusk) * 0.72,
				background: `linear-gradient(${C.indigo100} 0%, #f4f7ff 38%, #fff4e6 58%, rgba(255,255,255,0) 75%)`}} />
			<AbsoluteFill style={{opacity: (1 - dusk) * 0.35, background: 'rgba(252,252,252,1)', mixBlendMode: 'soft-light'}} />
			{/* cowshed smoke curling up at dusk */}
			<svg viewBox="0 0 1920 1080" style={{position: 'absolute', inset: 0, opacity: smoke * dusk}}>
				{Array.from({length: 7}).map((_, i) => {
					const k = ((t * 0.12 + i / 7) % 1);
					return <circle key={i} cx={1120 + Math.sin(k * 6 + i) * 30 + k * 60} cy={560 - k * 330} r={18 + k * 60}
						fill="#c9cdf3" opacity={0.18 * (1 - k)} />;
				})}
			</svg>
		</AbsoluteFill>
	);
};

const Person: React.FC<{x: number; y: number; s: number; sit?: number; color: string}> = ({x, y, s, sit = 0, color}) => (
	<g transform={`translate(${x},${y}) scale(${s})`} fill={color}>
		<circle cx="0" cy={-170 + 50 * sit} r="34" />
		<path d={`M-48,${-130 + 50 * sit} Q0,${-150 + 50 * sit} 48,${-130 + 50 * sit} L62,${sit ? 20 : 40} Q0,${sit ? 34 : 56} -62,${sit ? 20 : 40} Z`} />
		{sit ? <path d="M-62,20 Q-10,60 70,40 L80,58 Q-20,82 -70,46 Z" /> : <path d="M-34,40 L-26,150 L-6,150 L-4,52 L6,52 L8,150 L28,150 L34,40 Z" />}
	</g>
);

const Room: React.FC<{t: number; lines: Line[]}> = ({t, lines}) => {
	const flicker = 0.82 + 0.12 * Math.sin(t * 7.3) + 0.06 * Math.sin(t * 13.1 + 1);
	const ending = interpolate(t, [at(lines, 27), at(lines, 27) + 8], [1, 0.55], clamp);
	const glow = flicker * ending;
	// Ratan: at the door from L12, comes in with the pipe at L16, sits at his feet at L20
	const atDoor = interpolate(t, [at(lines, 12) - 0.6, at(lines, 12)], [0, 1], clamp);
	const walk = interpolate(t, [at(lines, 16), at(lines, 16) + 3], [0, 1], {...clamp, easing: ease});
	const sit = interpolate(t, [at(lines, 20), at(lines, 20) + 2.5], [0, 1], {...clamp, easing: ease});
	const rx = interpolate(walk, [0, 1], [1540, 1120]) - 230 * sit;
	const ry = 860 + 30 * sit;
	const drift = interpolate(t, [at(lines, 10), at(lines, 28) || at(lines, 27) + 20], [0, 1], clamp);
	return (
		<AbsoluteFill style={{transform: `scale(${1.04 + 0.05 * drift}) translateX(${-20 * drift}px)`}}>
			<svg viewBox="0 0 1920 1080" style={{width: '100%', height: '100%'}}>
				<defs>
					<radialGradient id="lampGlow" cx="0.5" cy="0.5" r="0.5">
						<stop offset="0" stopColor={C.sunSoft} stopOpacity={0.95 * glow} />
						<stop offset="0.35" stopColor={C.sun} stopOpacity={0.35 * glow} />
						<stop offset="1" stopColor={C.sun} stopOpacity="0" />
					</radialGradient>
					<linearGradient id="wall" x1="0" y1="0" x2="0" y2="1">
						<stop offset="0" stopColor="#120f3e" />
						<stop offset="1" stopColor="#231a55" />
					</linearGradient>
				</defs>
				<rect width="1920" height="1080" fill="url(#wall)" />
				<g transform="translate(0,-110)">
				{/* the window: the night outside */}
				<rect x="1180" y="170" width="300" height="250" rx="8" fill="#0b0b3a" stroke="#3a2d78" strokeWidth="10" />
				{Array.from({length: 14}).map((_, i) => (
					<circle key={i} cx={1195 + random(`w${i}`) * 270} cy={185 + random(`h${i}`) * 220} r={1.6} fill="#fff"
						opacity={0.4 + 0.5 * Math.abs(Math.sin(t + i))} />
				))}
				<line x1="1330" y1="170" x2="1330" y2="420" stroke="#3a2d78" strokeWidth="8" />
				{/* the doorway, opening on the dark courtyard */}
				<rect x="1500" y="360" width="250" height="560" fill="#1b1d6a" />
				<rect x="1500" y="360" width="250" height="560" fill="none" stroke="#2e2470" strokeWidth="14" />
				{/* the lamp's light on the wall, and the shadows it throws */}
				<ellipse cx="640" cy="560" rx={720 * glow} ry={460 * glow} fill="url(#lampGlow)" />
				<g opacity={0.28 * glow} style={{filter: 'blur(6px)'}}>
					<Person x={420} y={760} s={2.1} sit={1} color="#05051f" />
					{atDoor > 0 ? <Person x={rx - 520} y={ry - 60} s={1.5 * (0.8 + 0.2 * walk)} sit={sit} color="#05051f" /> : null}
				</g>
				{/* floor, the low wooden bed (chouki) and the lamp */}
				<rect y="900" width="1920" height="320" fill="#0d0b33" />
				<rect x="380" y="760" width="520" height="40" rx="6" fill="#3a2a5e" />
				<rect x="400" y="800" width="24" height="110" fill="#2a1f4a" />
				<rect x="856" y="800" width="24" height="110" fill="#2a1f4a" />
				<path d={`M628,752 q12,-${26 * glow} 0,-${48 * glow} q-12,22 0,48 z`} fill={C.sunSoft} />
				<ellipse cx="628" cy="756" rx="26" ry="9" fill="#5a3a2a" />
				{/* the postmaster on the chouki, Ratan by the door, then at his feet */}
				<Person x={720} y={760} s={1.05} sit={1} color="#070722" />
				{atDoor > 0 ? <g opacity={atDoor}><Person x={rx} y={ry} s={0.78} sit={sit} color="#070722" /></g> : null}
				</g>
			</svg>
		</AbsoluteFill>
	);
};

const Memory: React.FC<{t: number; t0: number}> = ({t, t0}) => {
	const k = t - t0;
	return (
		<AbsoluteFill style={{background: `linear-gradient(${C.indigo200}, ${C.indigo100} 55%, #eef3ff)`}}>
			<svg viewBox="0 0 1920 1080" style={{width: '100%', height: '100%', transform: `scale(${1.05 + 0.02 * k})`}}>
				<ellipse cx="960" cy="860" rx="900" ry="190" fill={C.indigo300} opacity="0.75" />
				{Array.from({length: 9}).map((_, i) => (
					<ellipse key={i} cx={960} cy={860} rx={120 + ((k * 60 + i * 90) % 800)} ry={(120 + ((k * 60 + i * 90) % 800)) * 0.2}
						fill="none" stroke="#fff" strokeOpacity={0.35 * (1 - ((k * 60 + i * 90) % 800) / 800)} strokeWidth="2" />
				))}
				{/* reeds */}
				{Array.from({length: 16}).map((_, i) => (
					<path key={i} d={`M${150 + i * 18},700 q${8 + Math.sin(k + i) * 6},-90 ${4 + i % 3},-${150 + (i % 4) * 30}`}
						stroke={C.indigo700} strokeWidth="4" fill="none" opacity="0.55" />
				))}
				{/* two small children on the bank; one holds the broken branch as a rod */}
				<g fill={C.indigo900}>
					<Person x={760} y={690} s={0.55} color={C.indigo900} />
					<Person x={860} y={700} s={0.45} color={C.indigo900} />
				</g>
				<path d={`M800,600 L1020,${520 + Math.sin(k * 1.5) * 8}`} stroke={C.indigo900} strokeWidth="6" strokeLinecap="round" />
				<path d={`M1020,${520 + Math.sin(k * 1.5) * 8} Q1030,700 1040,820`} stroke={C.indigo900} strokeWidth="1.6" fill="none" />
				{/* rain */}
				{Array.from({length: 120}).map((_, i) => {
					const x = random(`rx${i}`) * 2100 - 100, y = ((random(`ry${i}`) * 1200 + k * 900) % 1200) - 100;
					return <line key={i} x1={x} y1={y} x2={x - 14} y2={y + 46} stroke="#fff" strokeOpacity="0.55" strokeWidth="2" />;
				})}
			</svg>
			<div style={{position: 'absolute', inset: 0, boxShadow: 'inset 0 0 220px 80px rgba(252,252,252,0.95)'}} />
		</AbsoluteFill>
	);
};

const Home: React.FC<{t: number; t0: number}> = ({t, t0}) => {
	const k = t - t0;
	const lamp = interpolate(k, [1.5, 3], [0, 1], clamp);
	return (
		<AbsoluteFill style={{background: `linear-gradient(#141466, #2b2b9a 55%, ${C.indigo500})`}}>
			<svg viewBox="0 0 1920 1080" style={{width: '100%', height: '100%', transform: `scale(${1.03 + 0.015 * k})`}}>
				{/* a Calcutta house: two storeys, a balcony, shuttered windows */}
				<rect x="560" y="260" width="800" height="640" fill="#0c0c3f" />
				<rect x="540" y="240" width="840" height="30" fill="#0a0a33" />
				<rect x="560" y="540" width="800" height="18" fill="#0a0a33" />
				{Array.from({length: 22}).map((_, i) => <rect key={i} x={575 + i * 36} y="500" width="8" height="40" fill="#0a0a33" />)}
				{[640, 880, 1120].map((x, i) => (
					<rect key={x} x={x} y="320" width="140" height="170" rx="70" fill={i === 1 ? C.sunSoft : '#1b1b5c'} opacity={i === 1 ? 0.85 : 1} />
				))}
				{/* the courtyard tulsi and the evening lamp being lit */}
				<rect x="890" y="790" width="140" height="110" fill="#2a1f4a" />
				<path d="M960,790 q-40,-80 -10,-140 q30,40 10,140 z M960,790 q50,-70 30,-130 q-30,40 -30,130 z" fill="#1d4a2a" />
				<circle cx="960" cy="785" r={70 * lamp} fill={C.sunSoft} opacity={0.35 * lamp} />
				<path d={`M960,782 q8,-${18 * lamp} 0,-${32 * lamp} q-8,16 0,32 z`} fill={C.sunSoft} />
				<Person x={1080} y={900} s={0.95} color="#070722" />
			</svg>
			<div style={{position: 'absolute', inset: 0, boxShadow: 'inset 0 0 260px 90px rgba(13,13,82,0.85)'}} />
		</AbsoluteFill>
	);
};

// ---------- words on screen ----------
const Caption: React.FC<{t: number; lines: Line[]}> = ({t, lines}) => {
	const cur = [...lines].reverse().find((l) => l.start - 0.2 <= t && t <= l.end + 0.4);
	if (!cur) return null;
	const o = interpolate(t, [cur.start - 0.2, cur.start + 0.1, cur.end + 0.1, cur.end + 0.4], [0, 1, 1, 0], clamp);
	const color = ROLE[cur.speaker] ?? C.ink;
	return (
		<div style={{position: 'absolute', left: '10%', right: '10%', bottom: 60, opacity: o, transform: `translateY(${(1 - o) * 12}px)`,
			background: 'rgba(252,252,252,0.94)', border: `1px solid ${C.line}`, borderRadius: 28, padding: '22px 34px 24px',
			boxShadow: '0 18px 60px rgba(13,13,82,0.35)'}}>
			<div style={{display: 'flex', alignItems: 'center', gap: 12, fontFamily: FONT.bnDisplay, fontWeight: 500, fontSize: 28, color, marginBottom: 4}}>
				<div style={{width: 12, height: 12, borderRadius: 6, background: color}} />{cur.name}
			</div>
			<div style={{fontFamily: FONT.bn, fontSize: 40, lineHeight: 1.35, color: C.ink}}>{cur.text}</div>
		</div>
	);
};

const Card: React.FC<{o: number; children: React.ReactNode}> = ({o, children}) => (
	<AbsoluteFill style={{opacity: o, background: C.surface, justifyContent: 'center', alignItems: 'center', textAlign: 'center', overflow: 'hidden'}}>
		<SunHalo x="50%" y={-60} size={1100} />
		<div style={{position: 'relative', display: 'flex', flexDirection: 'column', alignItems: 'center', marginTop: 130}}>{children}</div>
	</AbsoluteFill>
);

export const DirectorsCut: React.FC<Props> = ({edl}) => {
	const frame = useCurrentFrame();
	const {fps, durationInFrames} = useVideoConfig();
	if (!edl) return null;
	const t = frame / fps, total = durationInFrames / fps;
	const lines = linesOf(edl);
	const windows = SHOTS.map((s, i) => ({shot: s.shot, a: at(lines, s.from), b: i + 1 < SHOTS.length ? at(lines, SHOTS[i + 1].from) : total}));
	const XF = 0.9;
	const titleO = interpolate(t, [0, 0.4, Math.max(1.5, at(lines, 1) - 1), Math.max(2.2, at(lines, 1) - 0.2)], [1, 1, 1, 0], clamp);
	const endO = interpolate(t, [edl.duration - 0.5, edl.duration + 1.2], [0, 1], clamp);
	return (
		<AbsoluteFill style={{background: C.night}}>
			<Tracks edl={edl} />
			{windows.map((w, i) => {
				const o = interpolate(t, [w.a - XF, w.a, w.b, w.b + XF], [i === 0 ? 1 : 0, 1, 1, i === windows.length - 1 ? 1 : 0], clamp);
				if (o <= 0) return null;
				return (
					<AbsoluteFill key={i} style={{opacity: o}}>
						{w.shot === 'village' ? <Village t={t} lines={lines} /> : w.shot === 'room' ? <Room t={t} lines={lines} />
							: w.shot === 'memory' ? <Memory t={t} t0={w.a} /> : <Home t={t} t0={w.a} />}
					</AbsoluteFill>
				);
			})}
			<Caption t={t} lines={lines} />
			<Card o={titleO}>
				<Ripple width={240} color={C.indigo300} />
				<div style={{marginTop: 22}}><Eyebrow>A director's cut · <span style={{fontFamily: FONT.bnDisplay, letterSpacing: 0}}>দৃশ্য ১</span></Eyebrow></div>
				<div style={{fontFamily: FONT.bnDisplay, fontSize: 140, fontWeight: 500, color: C.ink, lineHeight: 1.1, marginTop: 18}}>প্রবাসীর সন্ধ্যা</div>
				<div style={{fontFamily: FONT.bnDisplay, fontSize: 42, color: C.muted, marginTop: 6}}>পোস্টমাস্টার · রবীন্দ্রনাথ ঠাকুর</div>
			</Card>
			<Card o={endO}>
				<Ripple width={220} color={C.indigo300} />
				<div style={{fontFamily: FONT.bnDisplay, fontSize: 80, fontWeight: 500, color: C.ink, marginTop: 14}}>শ্রুতি নাটক</div>
				<div style={{fontFamily: FONT.bn, fontSize: 30, color: C.ink2, marginTop: 10}}>কাহিনি: রবীন্দ্রনাথ ঠাকুর, “পোস্টমাস্টার”</div>
				<div style={{fontFamily: FONT.bn, fontSize: 26, color: C.muted, marginTop: 8}}>পরীক্ষামূলক নির্দেশনা · কণ্ঠ: Sarvam Bulbul · সম্পাদনা: Remotion</div>
				<Pill dark size={24} style={{marginTop: 30}}>Shruti Natok · {POWERED}</Pill>
			</Card>
		</AbsoluteFill>
	);
};
