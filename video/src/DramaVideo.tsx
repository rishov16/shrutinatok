// The audio drama as a video: an illustrated Bengali village at dusk, drawn in code in Sarvam's
// colours (an indigo sky melting into an orange sun), with a lamp that flickers with the
// soundtrack, captions on light cards that follow each line in the speaker's colour, a title
// card, a scene chip and closing credits. The sound is Remotion's own mix of the edit decision
// list (the same tracks as the Soundtrack composition).
import React from 'react';
import {AbsoluteFill, Easing, interpolate, random, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {useAudioData, visualizeAudio} from '@remotion/media-utils';
import edl from '../public/edl.json';
import {Tracks} from './studio/Tracks';
import {C, Eyebrow, FONT, Pill, POWERED, ROLE, Ripple, SunHalo} from './brand';

const titleFont = FONT.bnDisplay;
const bodyFont = FONT.bn;
export const END_CARD = 4; // seconds after the soundtrack

const COLORS = ROLE;
const ease = Easing.bezier(0.33, 0, 0.2, 1);
const bnDigits = (s: string) => s.replace(/[0-9]/g, (d) => '০১২৩৪৫৬৭৮৯'[Number(d)]);

// ---------- the scene ----------
const Sky: React.FC<{t: number}> = ({t}) => (
	<>
		<defs>
			<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
				<stop offset="0" stopColor={C.night} />
				<stop offset="0.34" stopColor="#1c1c8f" />
				<stop offset="0.56" stopColor={C.indigo700} />
				<stop offset="0.72" stopColor={C.indigo300} />
				<stop offset="0.86" stopColor={C.sunSoft} />
				<stop offset="1" stopColor={C.sun} />
			</linearGradient>
			<radialGradient id="sunHalo">
				<stop offset="0" stopColor={C.sun} stopOpacity="1" />
				<stop offset="0.32" stopColor={C.sunSoft} stopOpacity="0.85" />
				<stop offset="0.6" stopColor={C.periwinkle} stopOpacity="0.45" />
				<stop offset="1" stopColor={C.periwinkle} stopOpacity="0" />
			</radialGradient>
			<radialGradient id="lamp">
				<stop offset="0" stopColor="#ffd27a" stopOpacity="0.95" />
				<stop offset="0.5" stopColor="#ff9a3c" stopOpacity="0.35" />
				<stop offset="1" stopColor="#ff9a3c" stopOpacity="0" />
			</radialGradient>
			<linearGradient id="water" x1="0" y1="0" x2="0" y2="1">
				<stop offset="0" stopColor="#2b2b9a" />
				<stop offset="1" stopColor="#0a0a3a" />
			</linearGradient>
		</defs>
		<rect x="0" y="0" width="2200" height="700" fill="url(#sky)" />
		{Array.from({length: 70}).map((_, i) => {
			const x = random(`sx${i}`) * 2200, y = random(`sy${i}`) * 420;
			const tw = 0.35 + 0.65 * Math.abs(Math.sin(t * (0.6 + random(`st${i}`)) + i));
			return <circle key={i} cx={x} cy={y} r={random(`sr${i}`) * 1.8 + 0.6} fill="#fff" opacity={tw * 0.8} />;
		})}
		<circle cx="1640" cy="600" r="360" fill="url(#sunHalo)" />
		<circle cx="1640" cy="600" r="110" fill={C.sun} />
	</>
);

const Palm: React.FC<{x: number; h: number; lean: number}> = ({x, h, lean}) => (
	<g fill="#0d0d45">
		<path d={`M${x},640 Q${x + lean * 0.5},${640 - h * 0.5} ${x + lean},${640 - h} l6,0 Q${x + lean * 0.5 + 8},${640 - h * 0.5} ${x + 12},640 Z`} />
		{[-70, -35, 0, 35, 70, 110, -110].map((a, i) => (
			<path key={i} transform={`translate(${x + lean + 3},${640 - h}) rotate(${a})`}
				d="M0,0 C30,-18 70,-10 110,22 C70,4 34,0 0,6 Z" />
		))}
	</g>
);

const Hut: React.FC<{flame: number}> = ({flame}) => (
	<g>
		{/* lamp light spilling out of the door */}
		<ellipse cx="760" cy="600" rx={240 + flame * 60} ry={120 + flame * 30} fill="url(#lamp)" opacity={0.55 + flame * 0.35} />
		<rect x="620" y="470" width="300" height="170" fill="#1a1450" />
		<path d="M580,480 L770,360 L960,480 Z" fill="#241a5c" />
		<path d="M600,478 L770,372 L940,478" fill="none" stroke="#3a2d78" strokeWidth="4" />
		{Array.from({length: 18}).map((_, i) => (
			<line key={i} x1={600 + i * 20} y1="482" x2={612 + i * 20} y2="500" stroke="#33287a" strokeWidth="3" />
		))}
		<rect x="735" y="535" width="64" height="105" fill={`rgb(${240 + flame * 15},${110 + flame * 70},${20 + flame * 40})`} />
		<circle cx="767" cy="590" r={6 + flame * 5} fill="#fff2c4" />
	</g>
);

const Fireflies: React.FC<{t: number}> = ({t}) => (
	<>
		{Array.from({length: 26}).map((_, i) => {
			const bx = random(`fx${i}`) * 2000, by = 470 + random(`fy${i}`) * 220;
			const x = bx + Math.sin(t * 0.4 + i) * 40, y = by + Math.cos(t * 0.55 + i * 1.7) * 18;
			const glow = Math.max(0, Math.sin(t * (1.1 + random(`fp${i}`)) + i * 2));
			return <circle key={i} cx={x} cy={y} r={2.6} fill="#ffd9a8" opacity={glow * 0.9} />;
		})}
	</>
);

export const Scene: React.FC<{t: number; total: number; flame: number}> = ({t, total, flame}) => {
	// slow camera drift: a gentle push-in and pan across the whole drama
	const k = interpolate(t, [0, total], [0, 1], {extrapolateRight: 'clamp', easing: ease});
	const scale = 1.06 + 0.08 * k;
	const tx = -40 - 120 * k;
	return (
		<svg viewBox="0 0 2200 1240" style={{position: 'absolute', width: '100%', height: '100%'}} preserveAspectRatio="xMidYMid slice">
			<g transform={`translate(${tx},0) scale(${scale})`} style={{transformOrigin: '1100px 620px'}}>
				<Sky t={t} />
				<path d="M0,610 Q300,560 640,600 T1400,590 T2200,600 L2200,700 L0,700 Z" fill="#14145e" />
				<Palm x={300} h={300} lean={-30} />
				<Palm x={420} h={240} lean={20} />
				<Palm x={1250} h={330} lean={25} />
				<Palm x={1900} h={280} lean={-20} />
				<rect x="0" y="640" width="2200" height="80" fill="#0d0d45" />
				<Hut flame={flame} />
				{/* the pond and its reflections */}
				<rect x="0" y="700" width="2200" height="540" fill="url(#water)" />
				<ellipse cx="1640" cy="730" rx="150" ry="14" fill={C.sun} opacity="0.45" style={{mixBlendMode: 'screen'}} />
				<ellipse cx="1640" cy="770" rx="90" ry="8" fill={C.sunSoft} opacity="0.3" style={{mixBlendMode: 'screen'}} />
				<ellipse cx="770" cy="735" rx={90 + flame * 30} ry="8" fill="#ffb25a" opacity={0.2 + flame * 0.25} style={{mixBlendMode: 'screen'}} />
				{Array.from({length: 9}).map((_, i) => (
					<line key={i} x1={200 + i * 220 + Math.sin(t + i) * 20} y1={760 + i * 22} x2={320 + i * 220 + Math.sin(t + i) * 20}
						y2={760 + i * 22} stroke={C.indigo300} strokeWidth="2" opacity="0.3" />
				))}
				<Fireflies t={t} />
			</g>
		</svg>
	);
};

// ---------- words on screen ----------
const fade = (t: number, a: number, b: number, d = 0.5) =>
	interpolate(t, [a - d, a, b, b + d], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

const Caption: React.FC<{t: number}> = ({t}) => {
	const lines = (edl.voices as any[]).filter((v) => v.text);
	const cur = [...lines].reverse().find((v) => v.start - 0.15 <= t && t <= v.start + v.dur + 0.35);
	if (!cur) return null;
	const o = fade(t, cur.start, cur.start + cur.dur, 0.25);
	const rise = interpolate(o, [0, 1], [14, 0]);
	const color = COLORS[cur.speaker] ?? C.ink;
	return (
		<div style={{position: 'absolute', left: '9%', right: '9%', bottom: 64, opacity: o, transform: `translateY(${rise}px)`,
			background: 'rgba(252,252,252,0.94)', border: `1px solid ${C.line}`, borderRadius: 28, padding: '24px 36px 26px',
			boxShadow: '0 18px 60px rgba(13,13,82,0.35)'}}>
			<div style={{display: 'flex', alignItems: 'center', gap: 12, fontFamily: titleFont, fontWeight: 500, fontSize: 30, color, marginBottom: 6}}>
				<div style={{width: 12, height: 12, borderRadius: 6, background: color}} />
				{cur.name}{cur.pos === 'far' ? ' · দূর থেকে' : ''}
			</div>
			<div style={{fontFamily: bodyFont, fontSize: 44, lineHeight: 1.35, color: C.ink}}>{cur.text}</div>
		</div>
	);
};

// A light veil over the scene, with the sun rising behind the words (Sarvam's hero).
const Veil: React.FC<{o: number; children: React.ReactNode}> = ({o, children}) => (
	<AbsoluteFill style={{opacity: o, background: C.surface, justifyContent: 'center', alignItems: 'center', textAlign: 'center', overflow: 'hidden'}}>
		<SunHalo x="50%" y={-40} size={1100} />
		<div style={{position: 'relative', display: 'flex', flexDirection: 'column', alignItems: 'center'}}>{children}</div>
	</AbsoluteFill>
);

const TitleCard: React.FC<{t: number}> = ({t}) => {
	const o = fade(t, 0.3, 4.6, 0.9);
	const rise = interpolate(t, [0, 1.4], [18, 0], {extrapolateRight: 'clamp', easing: ease});
	return (
		<Veil o={o}>
			<div style={{transform: `translateY(${rise}px)`, display: 'flex', flexDirection: 'column', alignItems: 'center', marginTop: 120}}>
				<Ripple width={260} color={C.indigo300} />
				<div style={{marginTop: 26}}><Eyebrow>An audio drama · <span style={{fontFamily: titleFont, letterSpacing: 0}}>শ্রুতি নাটক</span></Eyebrow></div>
				<div style={{fontFamily: titleFont, fontSize: 150, fontWeight: 500, color: C.ink, lineHeight: 1.1, marginTop: 22, letterSpacing: '-0.01em'}}>{edl.title}</div>
				<div style={{fontFamily: titleFont, fontSize: 44, color: C.muted, marginTop: 8}}>রবীন্দ্রনাথ ঠাকুর</div>
				<Pill size={24} style={{marginTop: 46}}>Shruti Natok · {POWERED}</Pill>
			</div>
		</Veil>
	);
};

const SceneLabel: React.FC<{t: number; total: number}> = ({t, total}) => {
	const ch = [...edl.chapters].reverse().find((c) => c.t <= t);
	const o = fade(t, 5.2, total - 4, 0.8);
	return ch ? (
		<div style={{position: 'absolute', top: 50, left: 64, opacity: o}}>
			<Pill active size={26}><span style={{fontFamily: titleFont, color: C.ink}}>{bnDigits(ch.title)}</span></Pill>
		</div>
	) : null;
};

const EndCard: React.FC<{t: number; total: number}> = ({t, total}) => {
	const o = interpolate(t, [total - END_CARD - 2.5, total - END_CARD - 0.5], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
	return (
		<Veil o={o}>
			<div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 14, marginTop: 140, fontFamily: bodyFont, color: C.ink2}}>
				<Ripple width={220} color={C.indigo300} />
				<div style={{fontFamily: titleFont, fontSize: 84, fontWeight: 500, color: C.ink, marginTop: 10}}>শ্রুতি নাটক</div>
				<div style={{fontSize: 32}}>কাহিনি: রবীন্দ্রনাথ ঠাকুর, “পোস্টমাস্টার”</div>
				<div style={{fontSize: 27, color: C.muted}}>নাট্যরূপ ও অভিনয়-নির্দেশ: GLM 5.3 · কণ্ঠ: Sarvam Bulbul</div>
				<div style={{fontSize: 27, color: C.muted}}>শব্দ: Freesound (CC0) · সম্পাদনা ও মিশ্রণ: Remotion</div>
				<Pill dark size={24} style={{marginTop: 30}}>Shruti Natok · {POWERED}</Pill>
			</div>
		</Veil>
	);
};

// ---------- the composition ----------
export const DramaVideo: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps, durationInFrames} = useVideoConfig();
	const t = frame / fps;
	const total = durationInFrames / fps;
	const audio = useAudioData(staticFile('studio_mix.mp3'));
	let flame = 0.4;
	if (audio && t < audio.durationInSeconds) {
		const bins = visualizeAudio({fps, frame, audioData: audio, numberOfSamples: 16});
		flame = Math.min(1, (bins.slice(0, 6).reduce((a, b) => a + b, 0) / 6) * 3.2);
	}
	return (
		<AbsoluteFill style={{background: C.night}}>
			<Sequence name="soundtrack (Remotion mix)" layout="none"><Tracks edl={edl} /></Sequence>
			<Scene t={t} total={total} flame={flame} />
			<SceneLabel t={t} total={total} />
			<Caption t={t} />
			<TitleCard t={t} />
			<EndCard t={t} total={total} />
		</AbsoluteFill>
	);
};
