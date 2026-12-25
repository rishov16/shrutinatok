// "How it works" explainer (rendered as a GIF for the README): one moment of Tagore's
// "Postmaster" followed through the pipeline: the original text → the plan (characters and
// voices) → the script with acting marks → voices and mix → the finished audio drama.
import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {loadFont as loadTitle} from '@remotion/google-fonts/AnekBangla';
import {loadFont as loadBody} from '@remotion/google-fonts/HindSiliguri';
import edl from '../public/edl.json';
import {Scene} from './DramaVideo';

const {fontFamily: titleFont} = loadTitle();
const {fontFamily: bodyFont} = loadBody();

export const HOW_SECONDS = 22;
const STAGES = [
	{key: 'original', en: 'Original', bn: 'মূল গল্প', from: 0, to: 4.6},
	{key: 'plan', en: 'Plan', bn: 'পরিকল্পনা', from: 4.6, to: 8.6},
	{key: 'script', en: 'Script + acting', bn: 'নাট্যরূপ', from: 8.6, to: 13.6},
	{key: 'voices', en: 'Voices + mix', bn: 'কণ্ঠ ও মিশ্রণ', from: 13.6, to: 18},
	{key: 'drama', en: 'Audio drama', bn: 'শ্রুতি নাটক', from: 18, to: HOW_SECONDS},
];
const RED = '#ff5a64';
const INK = '#fbf3ea';
const MUTED = '#bfaeb0';
const COLORS: Record<string, string> = {narrator: '#f3d9a4', postmaster: '#9cc7ff', ratan: '#ff8a91'};
const ease = Easing.bezier(0.33, 0, 0.2, 1);

const appear = (t: number, at: number, d = 0.45) =>
	interpolate(t, [at, at + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
const window = (t: number, a: number, b: number, d = 0.4) =>
	interpolate(t, [a, a + d, b - d, b], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

const Progress: React.FC<{t: number}> = ({t}) => (
	<div style={{position: 'absolute', top: 44, left: 80, right: 80, display: 'flex', gap: 14, zIndex: 5}}>
		{STAGES.map((s, i) => {
			const active = t >= s.from && t < s.to;
			const done = t >= s.to;
			return (
				<div key={s.key} style={{flex: 1, borderTop: `6px solid ${active || done ? RED : '#4a2c2f'}`, paddingTop: 12,
					opacity: active ? 1 : done ? 0.75 : 0.45}}>
					<div style={{fontFamily: bodyFont, fontSize: 24, color: active ? INK : MUTED, fontWeight: 600}}>{i + 1}. {s.en}</div>
					<div style={{fontFamily: titleFont, fontSize: 22, color: active ? RED : MUTED}}>{s.bn}</div>
				</div>
			);
		})}
	</div>
);

const Panel: React.FC<{children: React.ReactNode; o: number}> = ({children, o}) => (
	<div style={{position: 'absolute', top: 190, left: 80, right: 80, bottom: 70, opacity: o,
		transform: `translateY(${(1 - o) * 18}px)`}}>{children}</div>
);

// ---------- 1. the original ----------
const Original: React.FC<{t: number}> = ({t}) => {
	const o = window(t, STAGES[0].from, STAGES[0].to);
	const hl = appear(t, 1.6, 0.6);
	return (
		<Panel o={o}>
			<div style={{fontFamily: bodyFont, fontSize: 28, color: MUTED, marginBottom: 18}}>
				Rabindranath Tagore · <span style={{fontFamily: titleFont}}>পোস্টমাস্টার</span> · the source text
			</div>
			<div style={{fontFamily: bodyFont, fontSize: 40, lineHeight: 1.6, color: INK, maxWidth: 1600}}>
				সন্ধ্যার সময় যখন গ্রামের গোয়ালঘর হইতে ধূম কুণ্ডলায়িত হইয়া উঠিত, ঝোপে ঝোপে ঝিল্লি ডাকিত… তখন ঘরের কোণে একটি ক্ষীণশিখা
				প্রদীপ জ্বালিয়া পোস্ট্‌মাস্টার ডাকিতেন—{' '}
				<span style={{background: `rgba(255,90,100,${0.35 * hl})`, borderRadius: 8, padding: '0 8px'}}>‘রতন’।</span>{' '}
				রতন দ্বারে বসিয়া এই ডাকের জন্য অপেক্ষা করিয়া থাকিত… বলিত,{' '}
				<span style={{background: `rgba(255,90,100,${0.35 * hl})`, borderRadius: 8, padding: '0 8px'}}>“কী গা বাবু, কেন ডাকছ।”</span>
			</div>
		</Panel>
	);
};

// ---------- 2. the plan ----------
const CAST = [
	{id: 'narrator', bn: 'কথক', en: 'Narrator', voice: 'Bimal', note: 'deep, an older storyteller'},
	{id: 'postmaster', bn: 'পোস্টমাস্টার', en: 'The Postmaster', voice: 'Arnab', note: 'young, lonely, from Calcutta'},
	{id: 'ratan', bn: 'রতন', en: 'Ratan', voice: 'Roopa', note: 'an orphan girl of twelve'},
];
const Plan: React.FC<{t: number}> = ({t}) => {
	const o = window(t, STAGES[1].from, STAGES[1].to);
	return (
		<Panel o={o}>
			<div style={{fontFamily: bodyFont, fontSize: 28, color: MUTED, marginBottom: 26}}>
				GLM 5.3 reads the whole story: tone, scenes, characters. Each part gets a native Bengali voice.
			</div>
			<div style={{display: 'flex', gap: 28}}>
				{CAST.map((c, i) => {
					const a = appear(t, STAGES[1].from + 0.4 + i * 0.5);
					return (
						<div key={c.id} style={{flex: 1, opacity: a, transform: `translateY(${(1 - a) * 22}px)`, background: '#241215',
							borderRadius: 18, padding: '30px 32px', borderTop: `8px solid ${COLORS[c.id]}`}}>
							<div style={{fontFamily: titleFont, fontSize: 50, fontWeight: 700, color: COLORS[c.id]}}>{c.bn}</div>
							<div style={{fontFamily: bodyFont, fontSize: 26, color: MUTED}}>{c.en} · {c.note}</div>
							<div style={{fontFamily: bodyFont, fontSize: 30, color: INK, marginTop: 22}}>voice: <b>{c.voice}</b> (Sarvam Bulbul)</div>
						</div>
					);
				})}
			</div>
			<div style={{fontFamily: bodyFont, fontSize: 28, color: INK, marginTop: 36, opacity: appear(t, STAGES[1].from + 2)}}>
				Scene 1 · <span style={{fontFamily: titleFont}}>প্রবাসীর সন্ধ্যা</span> · lonely evening → warmth of company
			</div>
		</Panel>
	);
};

// ---------- 3. the script ----------
const LINES = [
	{who: 'postmaster', marks: 'tender · pause 300', note: 'gentle call across the dusk', text: 'রতন!'},
	{who: 'ratan', marks: 'distant · restrained', note: 'calling back from the courtyard, busy', text: 'কী গা বাবু, কেন ডাকছ?'},
	{who: 'postmaster', marks: 'tender · measured', note: 'idle, affectionate question', text: 'তুই কী করছিস?'},
	{who: 'ratan', marks: 'brisk · natural', note: 'practical, matter-of-fact', text: 'এখনই চুলো ধরাতে হবে হেঁশেলে।'},
];
const Script: React.FC<{t: number}> = ({t}) => {
	const o = window(t, STAGES[2].from, STAGES[2].to);
	return (
		<Panel o={o}>
			<div style={{fontFamily: bodyFont, fontSize: 28, color: MUTED, marginBottom: 22}}>
				Written from the original in spoken Bengali, checked against it, then marked by the director.
			</div>
			{LINES.map((l, i) => {
				const a = appear(t, STAGES[2].from + 0.4 + i * 0.85);
				const name = CAST.find((c) => c.id === l.who)!.bn;
				return (
					<div key={i} style={{opacity: a, transform: `translateX(${(1 - a) * -26}px)`, marginBottom: 22,
						borderLeft: `8px solid ${COLORS[l.who]}`, paddingLeft: 24}}>
						<div style={{fontFamily: bodyFont, fontSize: 24, color: COLORS[l.who]}}>
							<span style={{fontFamily: titleFont, fontWeight: 700}}>{name}</span> · {l.marks} · “{l.note}”
						</div>
						<div style={{fontFamily: bodyFont, fontSize: 44, color: INK, lineHeight: 1.3}}>{l.text}</div>
					</div>
				);
			})}
		</Panel>
	);
};

// ---------- 4. voices and mix (from the real edit decision list) ----------
const Mix: React.FC<{t: number}> = ({t}) => {
	const o = window(t, STAGES[3].from, STAGES[3].to);
	// centre the window on the dialogue, so all three voices and the ducking are visible
	const firstDialogue = (edl.voices as any[]).find((v) => v.speaker && v.speaker !== 'narrator');
	const w0 = Math.max(0, (firstDialogue?.start ?? 0) - 9);
	const span = Math.min(30, edl.duration - w0);
	const W = 1500, L0 = 230;
	const x = (s: number) => L0 + ((s - w0) / span) * W;
	const play = interpolate(t, [STAGES[3].from + 0.5, STAGES[3].to - 0.4], [w0, w0 + span], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
	const lanes = [
		{label: 'কথক', id: 'narrator', y: 30}, {label: 'পোস্টমাস্টার', id: 'postmaster', y: 120}, {label: 'রতন', id: 'ratan', y: 210},
	];
	const speech = (edl.speech as [number, number][]).filter(([a, b]) => b > w0 && a < w0 + span);
	const duck = (s: number) => speech.some(([a, b]) => s >= a - 0.2 && s <= b + 0.3) ? 0.3 : 1;
	let path = '';
	for (let s = w0; s <= w0 + span; s += span / 300) path += `${path ? 'L' : 'M'}${x(s).toFixed(1)},${(420 - 70 * duck(s)).toFixed(1)}`;
	return (
		<Panel o={o}>
			<div style={{fontFamily: bodyFont, fontSize: 28, color: MUTED, marginBottom: 10}}>
				Each line voiced by Bulbul, placed in the scene's space; music drops under speech. Edited in Remotion.
			</div>
			<svg viewBox="0 0 1760 560" style={{width: '100%'}}>
				{lanes.map((ln) => (
					<g key={ln.id}>
						<text x="0" y={ln.y + 44} fontFamily={titleFont} fontSize="34" fill={COLORS[ln.id]}>{ln.label}</text>
						<line x1={L0} x2={L0 + W} y1={ln.y + 32} y2={ln.y + 32} stroke="#3a2226" strokeWidth="2" />
						{(edl.voices as any[]).filter((v) => v.speaker === ln.id && v.start + v.dur > w0 && v.start < w0 + span).map((v, i) => (
							<rect key={i} x={Math.max(L0, x(v.start))} y={ln.y + 8}
								width={Math.max(6, Math.min(L0 + W, x(v.start + v.dur)) - Math.max(L0, x(v.start)))} height="48" rx="8"
								fill={COLORS[ln.id]} opacity={play >= v.start ? 1 : 0.28} />
						))}
					</g>
				))}
				<text x="0" y="400" fontFamily={bodyFont} fontSize="28" fill={MUTED}>music</text>
				<path d={path} fill="none" stroke={RED} strokeWidth="5" />
				<text x="0" y="500" fontFamily={bodyFont} fontSize="28" fill={MUTED}>crickets</text>
				<rect x={L0} y="472" width={W} height="26" rx="6" fill={MUTED} opacity="0.3" />
				<line x1={x(play)} x2={x(play)} y1="0" y2="540" stroke={INK} strokeWidth="4" />
			</svg>
		</Panel>
	);
};

// ---------- 5. the drama ----------
const Drama: React.FC<{t: number}> = ({t}) => {
	const o = interpolate(t, [STAGES[4].from, STAGES[4].from + 0.6], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
	const cap = appear(t, STAGES[4].from + 1);
	return (
		<AbsoluteFill style={{opacity: o}}>
			<Scene t={t} total={HOW_SECONDS} flame={0.55 + 0.35 * Math.abs(Math.sin(t * 2.3))} />
			<div style={{position: 'absolute', top: 0, left: 0, right: 0, height: 200,
				background: 'linear-gradient(rgba(16,7,12,0.92), rgba(16,7,12,0))'}} />
			<div style={{position: 'absolute', left: '10%', right: '10%', bottom: 90, opacity: cap, background: 'rgba(10,6,16,0.66)',
				borderRadius: 18, padding: '22px 34px', borderLeft: `8px solid ${COLORS.ratan}`}}>
				<div style={{fontFamily: titleFont, fontWeight: 700, fontSize: 30, color: COLORS.ratan}}>রতন · দূর থেকে</div>
				<div style={{fontFamily: bodyFont, fontSize: 46, color: INK}}>কী গা বাবু, কেন ডাকছ?</div>
			</div>
		</AbsoluteFill>
	);
};

export const HowItWorks: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	return (
		<AbsoluteFill style={{background: '#16070a'}}>
			<Drama t={t} />
			<Original t={t} />
			<Plan t={t} />
			<Script t={t} />
			<Mix t={t} />
			<Progress t={t} />
		</AbsoluteFill>
	);
};
