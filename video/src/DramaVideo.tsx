// The audio drama as a video: an illustrated Bengali village at dusk, drawn in code, with a
// lamp that flickers with the soundtrack, captions that follow each line in the speaker's
// colour, a title card, a scene label and closing credits. The sound is Remotion's own mix
// of the edit decision list (the same tracks as the Soundtrack composition).
import React from 'react';
import {AbsoluteFill, Easing, interpolate, random, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {useAudioData, visualizeAudio} from '@remotion/media-utils';
import {loadFont as loadTitle} from '@remotion/google-fonts/AnekBangla';
import {loadFont as loadBody} from '@remotion/google-fonts/HindSiliguri';
import edl from '../public/edl.json';
import {Tracks} from './studio/Tracks';

const {fontFamily: titleFont} = loadTitle();
const {fontFamily: bodyFont} = loadBody();
export const END_CARD = 4; // seconds after the soundtrack

const COLORS: Record<string, string> = {narrator: '#f3d9a4', postmaster: '#9cc7ff', ratan: '#ff8a91'};
const ease = Easing.bezier(0.33, 0, 0.2, 1);
const bnDigits = (s: string) => s.replace(/[0-9]/g, (d) => '০১২৩৪৫৬৭৮৯'[Number(d)]);

// ---------- the scene ----------
const Sky: React.FC<{t: number}> = ({t}) => (
	<>
		<defs>
			<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
				<stop offset="0" stopColor="#0b0a24" />
				<stop offset="0.55" stopColor="#2a1838" />
				<stop offset="0.82" stopColor="#7a3a3a" />
				<stop offset="1" stopColor="#c46a3c" />
			</linearGradient>
			<radialGradient id="moonGlow">
				<stop offset="0" stopColor="#fff6d8" stopOpacity="0.55" />
				<stop offset="1" stopColor="#fff6d8" stopOpacity="0" />
			</radialGradient>
			<radialGradient id="lamp">
				<stop offset="0" stopColor="#ffd27a" stopOpacity="0.95" />
				<stop offset="0.5" stopColor="#ff9a3c" stopOpacity="0.35" />
				<stop offset="1" stopColor="#ff9a3c" stopOpacity="0" />
			</radialGradient>
			<linearGradient id="water" x1="0" y1="0" x2="0" y2="1">
				<stop offset="0" stopColor="#3a2238" />
				<stop offset="1" stopColor="#0c0a18" />
			</linearGradient>
		</defs>
		<rect x="0" y="0" width="2200" height="700" fill="url(#sky)" />
		{Array.from({length: 70}).map((_, i) => {
			const x = random(`sx${i}`) * 2200, y = random(`sy${i}`) * 420;
			const tw = 0.35 + 0.65 * Math.abs(Math.sin(t * (0.6 + random(`st${i}`)) + i));
			return <circle key={i} cx={x} cy={y} r={random(`sr${i}`) * 1.8 + 0.6} fill="#fff" opacity={tw * 0.8} />;
		})}
		<circle cx="1640" cy="150" r="160" fill="url(#moonGlow)" />
		<circle cx="1640" cy="150" r="46" fill="#fbefd0" />
	</>
);

const Palm: React.FC<{x: number; h: number; lean: number}> = ({x, h, lean}) => (
	<g fill="#120a14">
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
		<rect x="620" y="470" width="300" height="170" fill="#2a1612" />
		<path d="M580,480 L770,360 L960,480 Z" fill="#3c2414" />
		<path d="M600,478 L770,372 L940,478" fill="none" stroke="#5a3a1e" strokeWidth="4" />
		{Array.from({length: 18}).map((_, i) => (
			<line key={i} x1={600 + i * 20} y1="482" x2={612 + i * 20} y2="500" stroke="#4a2e16" strokeWidth="3" />
		))}
		<rect x="735" y="535" width="64" height="105" fill={`rgb(${235 + flame * 20},${150 + flame * 60},${70 + flame * 30})`} />
		<circle cx="767" cy="590" r={6 + flame * 5} fill="#fff2c4" />
	</g>
);

const Fireflies: React.FC<{t: number}> = ({t}) => (
	<>
		{Array.from({length: 26}).map((_, i) => {
			const bx = random(`fx${i}`) * 2000, by = 470 + random(`fy${i}`) * 220;
			const x = bx + Math.sin(t * 0.4 + i) * 40, y = by + Math.cos(t * 0.55 + i * 1.7) * 18;
			const glow = Math.max(0, Math.sin(t * (1.1 + random(`fp${i}`)) + i * 2));
			return <circle key={i} cx={x} cy={y} r={2.6} fill="#e9ff8a" opacity={glow * 0.9} />;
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
				<path d="M0,610 Q300,560 640,600 T1400,590 T2200,600 L2200,700 L0,700 Z" fill="#1a0f1c" />
				<Palm x={300} h={300} lean={-30} />
				<Palm x={420} h={240} lean={20} />
				<Palm x={1250} h={330} lean={25} />
				<Palm x={1900} h={280} lean={-20} />
				<rect x="0" y="640" width="2200" height="80" fill="#140b14" />
				<Hut flame={flame} />
				{/* the pond and its reflections */}
				<rect x="0" y="700" width="2200" height="540" fill="url(#water)" />
				<ellipse cx="1640" cy="760" rx="60" ry="10" fill="#fbefd0" opacity="0.25" />
				<ellipse cx="770" cy="735" rx={90 + flame * 30} ry="8" fill="#ffb25a" opacity={0.2 + flame * 0.25} />
				{Array.from({length: 9}).map((_, i) => (
					<line key={i} x1={200 + i * 220 + Math.sin(t + i) * 20} y1={760 + i * 22} x2={320 + i * 220 + Math.sin(t + i) * 20}
						y2={760 + i * 22} stroke="#6a4a5a" strokeWidth="2" opacity="0.35" />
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
	const color = COLORS[cur.speaker] ?? '#fff';
	return (
		<div style={{position: 'absolute', left: '8%', right: '8%', bottom: 70, opacity: o, transform: `translateY(${rise}px)`,
			background: 'rgba(10,6,16,0.62)', borderRadius: 18, padding: '22px 34px', borderLeft: `8px solid ${color}`}}>
			<div style={{fontFamily: titleFont, fontWeight: 700, fontSize: 30, color, marginBottom: 6}}>
				{cur.name}{cur.pos === 'far' ? ' · দূর থেকে' : ''}
			</div>
			<div style={{fontFamily: bodyFont, fontSize: 44, lineHeight: 1.35, color: '#fbf3ea'}}>{cur.text}</div>
		</div>
	);
};

const TitleCard: React.FC<{t: number}> = ({t}) => {
	const o = fade(t, 0.6, 5.2, 0.9);
	return (
		<AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', opacity: o, background: `rgba(8,5,14,${0.55 * o})`}}>
			<div style={{fontFamily: titleFont, fontSize: 132, fontWeight: 800, color: '#fbefd0', lineHeight: 1.05}}>{edl.title}</div>
			<div style={{fontFamily: titleFont, fontSize: 46, color: '#ff8a91', marginTop: 18}}>রবীন্দ্রনাথ ঠাকুর</div>
			<div style={{fontFamily: bodyFont, fontSize: 30, color: '#d9c7b8', marginTop: 30, letterSpacing: 2}}>শ্রুতি নাটক · Shruti Natok</div>
		</AbsoluteFill>
	);
};

const SceneLabel: React.FC<{t: number; total: number}> = ({t, total}) => {
	const ch = [...edl.chapters].reverse().find((c) => c.t <= t);
	const o = fade(t, 5.6, total - 4, 0.8);
	return ch ? (
		<div style={{position: 'absolute', top: 54, left: 70, opacity: o, fontFamily: titleFont, fontSize: 34, color: '#fbefd0',
			textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>{bnDigits(ch.title)}</div>
	) : null;
};

const EndCard: React.FC<{t: number; total: number}> = ({t, total}) => {
	const o = interpolate(t, [total - END_CARD - 2.5, total - END_CARD - 0.5], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
	return (
		<AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', opacity: o, background: `rgba(8,5,14,${0.8 * o})`,
			fontFamily: bodyFont, color: '#fbf3ea', textAlign: 'center', gap: 14}}>
			<div style={{fontFamily: titleFont, fontSize: 64, fontWeight: 800, color: '#fbefd0'}}>শ্রুতি নাটক</div>
			<div style={{fontSize: 30}}>কাহিনি: রবীন্দ্রনাথ ঠাকুর, “পোস্টমাস্টার”</div>
			<div style={{fontSize: 26, color: '#d9c7b8'}}>নাট্যরূপ ও অভিনয়-নির্দেশ: GLM 5.3 · কণ্ঠ: Sarvam Bulbul</div>
			<div style={{fontSize: 26, color: '#d9c7b8'}}>শব্দ: Freesound (CC0) · সম্পাদনা ও মিশ্রণ: Remotion</div>
		</AbsoluteFill>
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
		<AbsoluteFill style={{background: '#0b0a18'}}>
			<Sequence name="soundtrack (Remotion mix)" layout="none"><Tracks edl={edl} /></Sequence>
			<Scene t={t} total={total} flame={flame} />
			<SceneLabel t={t} total={total} />
			<Caption t={t} />
			<TitleCard t={t} />
			<EndCard t={t} total={total} />
		</AbsoluteFill>
	);
};
