// Shruti Natok's look, in the visual language of Sarvam AI (sarvam.ai), whose voices and models it is
// built on: an off-white canvas, near-black type set large and light with tight tracking, an orange
// sun with an indigo halo, hairline cards with generous radii, pill-shaped chips and buttons, and
// small mono eyebrows. Colours are Sarvam's published palette (their CSS variables); the fonts are
// free stand-ins for Sarvam's licensed faces (Season Mix → Instrument Sans, Matter → Figtree,
// Matter Mono → DM Mono). Sarvam's own logo and logomark are never used: the ornament is our own.
import React from 'react';
import {loadFont as loadDisplay} from '@remotion/google-fonts/InstrumentSans';
import {loadFont as loadBody} from '@remotion/google-fonts/Figtree';
import {loadFont as loadMono} from '@remotion/google-fonts/DMMono';
import {loadFont as loadBnDisplay} from '@remotion/google-fonts/AnekBangla';
import {loadFont as loadBnBody} from '@remotion/google-fonts/HindSiliguri';

export const FONT = {
	display: loadDisplay().fontFamily,
	body: loadBody().fontFamily,
	mono: loadMono().fontFamily,
	bnDisplay: loadBnDisplay().fontFamily,
	bn: loadBnBody().fontFamily,
};

export const C = {
	surface: '#fcfcfc',
	surface2: '#f5f5f5',
	card: '#ffffff',
	line: '#e6e6e6',
	ink: '#1f1f1f',
	ink2: '#3d3d3d',
	muted: '#666666',
	button: '#1e2033',
	black: '#141414',
	indigo50: '#fafcff',
	indigo100: '#e8effc',
	indigo200: '#d2dff9',
	indigo300: '#a7c0f1',
	indigo500: '#6a88e2',
	indigo700: '#4250d5',
	indigo800: '#3333cc',
	indigo900: '#212191',
	indigo950: '#11115b',
	night: '#0d0d52',
	periwinkle: '#bed2ff',
	sun: '#f9730c',
	sunSoft: '#ffb053',
	orange800: '#e6651b',
	pink500: '#b12060',
	green600: '#6ea335',
};

// One colour per voice in the drama (captions, tracks, cards).
export const ROLE: Record<string, string> = {narrator: C.indigo700, postmaster: C.orange800, ratan: C.pink500};

// Sarvam's signature band: indigo → orange → indigo.
export const WAVY = `linear-gradient(#f4f7ff, ${C.periwinkle} 17%, ${C.sunSoft} 32%, ${C.sun} 53%, ${C.sunSoft} 70%, ${C.periwinkle} 80%, #fff)`;
// Their deep-indigo panels.
export const NIGHT = `radial-gradient(70% 80% at 78% 45%, #3a3ad6, #1c1c8f 45%, ${C.night})`;

// The sun with its halo, as on Sarvam's hero: an orange core melting into periwinkle, then white.
export const SunHalo: React.FC<{x: string | number; y: string | number; size: number; opacity?: number}> = ({x, y, size, opacity = 1}) => (
	<div style={{position: 'absolute', left: x, top: y, width: size, height: size, transform: 'translate(-50%, -50%)', opacity,
		borderRadius: '50%', filter: `blur(${size * 0.05}px)`,
		background: `radial-gradient(circle, ${C.sun} 0%, ${C.sun} 30%, ${C.sunSoft} 40%, ${C.periwinkle} 52%, ${C.indigo100} 62%, rgba(252,252,252,0) 72%)`}} />
);

// A faint dot grid, as behind Sarvam's sections.
export const DotGrid: React.FC<{opacity?: number}> = ({opacity = 0.6}) => (
	<div style={{position: 'absolute', inset: 0, opacity,
		backgroundImage: `radial-gradient(circle, ${C.line} 1.6px, transparent 1.9px)`, backgroundSize: '28px 28px'}} />
);

// Our own ornament: a voice rippling out on both sides of a dot.
export const Ripple: React.FC<{width?: number; color?: string; opacity?: number}> = ({width = 220, color = C.indigo300, opacity = 1}) => (
	<svg width={width} height={width * 0.16} viewBox="0 0 220 36" style={{opacity}}>
		<line x1="0" y1="18" x2="78" y2="18" stroke={color} strokeWidth="1.4" />
		<line x1="142" y1="18" x2="220" y2="18" stroke={color} strokeWidth="1.4" />
		{[8, 15, 22].map((r) => (
			<g key={r} fill="none" stroke={color} strokeWidth="1.6" strokeLinecap="round">
				<path d={`M${110 - r},${18 - r * 0.55} Q${110 - r - r * 0.5},18 ${110 - r},${18 + r * 0.55}`} />
				<path d={`M${110 + r},${18 - r * 0.55} Q${110 + r + r * 0.5},18 ${110 + r},${18 + r * 0.55}`} />
			</g>
		))}
		<circle cx="110" cy="18" r="3.4" fill={color} />
	</svg>
);

// A four-point sparkle, used as a bullet.
export const Sparkle: React.FC<{size?: number; color?: string}> = ({size = 22, color = C.indigo500}) => (
	<svg width={size} height={size} viewBox="0 0 24 24"><path d="M12 0 C13 8 16 11 24 12 C16 13 13 16 12 24 C11 16 8 13 0 12 C8 11 11 8 12 0 Z" fill={color} /></svg>
);

// Small mono label above a heading (Sarvam's eyebrow).
export const Eyebrow: React.FC<{children: React.ReactNode; color?: string; size?: number}> = ({children, color = C.indigo900, size = 22}) => (
	<div style={{fontFamily: FONT.mono, fontSize: size, letterSpacing: '0.12em', textTransform: 'uppercase', color}}>{children}</div>
);

export const Pill: React.FC<{children: React.ReactNode; active?: boolean; dark?: boolean; size?: number; style?: React.CSSProperties}> = (
	{children, active, dark, size = 24, style},
) => (
	<div style={{display: 'inline-flex', alignItems: 'center', gap: 10, borderRadius: 999, padding: `${size * 0.42}px ${size * 0.95}px`,
		fontFamily: FONT.body, fontWeight: 500, fontSize: size,
		whiteSpace: 'nowrap',
		background: dark ? C.button : active ? C.card : C.surface2, color: dark ? '#fff' : active ? C.ink : C.muted,
		border: `1px solid ${dark ? C.button : active ? C.indigo200 : C.line}`,
		boxShadow: dark ? 'inset 0 1px 0 rgba(255,255,255,0.25), inset 0 -2px 0 rgba(0,0,0,0.25)' : active ? `0 6px 24px rgba(66,80,213,0.12)` : 'none',
		...style}}>{children}</div>
);

export const Card: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
	<div style={{background: C.card, border: `1px solid ${C.line}`, borderRadius: 28, boxShadow: '0 10px 40px rgba(20,20,60,0.06)', ...style}}>
		{children}
	</div>
);

export const POWERED = 'powered by Sarvam AI';
