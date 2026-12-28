// Shared pieces for the README diagrams, in Sarvam's visual language: gradient icon tiles (as on
// sarvam.ai's product cards), white line icons, hairline cards, mono numbering and soft connectors.
import React from 'react';
import {Img, staticFile} from 'remotion';
import {C, FONT} from './brand';

export type Kind = 'sarvam' | 'gemini' | 'remotion' | 'code' | 'you' | 'result';

export const TILE: Record<Kind, {bg: string; label: string; ink: string}> = {
	sarvam: {bg: 'linear-gradient(140deg, #ffc27a 0%, #f9730c 55%, #e6651b 100%)', label: 'Sarvam AI', ink: '#a5460f'},
	gemini: {bg: 'linear-gradient(140deg, #e8effc 0%, #a7c0f1 45%, #6a88e2 100%)', label: 'Gemini', ink: C.indigo800},
	remotion: {bg: 'linear-gradient(140deg, #4a4ae0 0%, #1c1c8f 55%, #0d0d52 100%)', label: 'Remotion', ink: C.indigo900},
	code: {bg: 'linear-gradient(140deg, #f5f5f5 0%, #d9d9d9 100%)', label: 'Code', ink: C.muted},
	you: {bg: 'linear-gradient(140deg, #fff8e6 0%, #ffcb79 100%)', label: 'You', ink: '#a27224'},
	result: {bg: 'linear-gradient(140deg, #ffb053 0%, #f9730c 100%)', label: 'Result', ink: '#a5460f'},
};

const P = {fill: 'none', stroke: '#fff', strokeWidth: 1.7, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const};
export type IconName = 'story' | 'read' | 'split' | 'plan' | 'choose' | 'write' | 'mic' | 'ear' | 'music' | 'wave' | 'edit' | 'check' | 'play' | 'file' | 'shield' | 'globe';

export const Icon: React.FC<{name: IconName; size?: number; color?: string}> = ({name, size = 26, color = '#fff'}) => {
	const p = {...P, stroke: color};
	const g: Record<IconName, React.ReactNode> = {
		story: <><path d="M4 5.5C6.5 4.5 9.5 4.5 12 6c2.5-1.5 5.5-1.5 8-.5V19c-2.5-1-5.5-1-8 .5-2.5-1.5-5.5-1.5-8-.5z" {...p} /><path d="M12 6v13.5" {...p} /></>,
		read: <><rect x="5" y="3.5" width="14" height="17" rx="2.5" {...p} /><path d="M8.5 8h7M8.5 11.5h7M8.5 15h4.5" {...p} /></>,
		split: <><path d="M12 3.5 20 8l-8 4.5L4 8z" {...p} /><path d="m4 12 8 4.5 8-4.5M4 16l8 4.5 8-4.5" {...p} /></>,
		plan: <><rect x="3.5" y="4.5" width="17" height="15" rx="2.5" {...p} /><path d="M3.5 9h17M9 9v10.5" {...p} /></>,
		choose: <><circle cx="12" cy="8" r="3.5" {...p} /><path d="M5 20c1-3.5 4-5.5 7-5.5s6 2 7 5.5" {...p} /></>,
		write: <><path d="M15.5 4.5 19.5 8.5 9 19H5v-4z" {...p} /><path d="m13 7 4 4" {...p} /></>,
		mic: <><rect x="9" y="3.5" width="6" height="11" rx="3" {...p} /><path d="M6 11.5a6 6 0 0 0 12 0M12 17.5v3" {...p} /></>,
		ear: <><path d="M7.5 9.5a4.5 4.5 0 1 1 9 0c0 3-2.5 3.5-3 6-.4 2-1.8 3-3.3 3" {...p} /><path d="M10.5 9.5a1.5 1.5 0 1 1 3 0" {...p} /></>,
		music: <><path d="M9.5 17.5V6l10-2v11.5" {...p} /><circle cx="7.5" cy="17.5" r="2" {...p} /><circle cx="17.5" cy="15.5" r="2" {...p} /></>,
		wave: <><path d="M4 12h1.5M7.5 8v8M11 5v14M14.5 9v6M18 7v10M20.5 12H20" {...p} /></>,
		edit: <><path d="M5 7h9M18 7h1M5 12h3M12 12h7M5 17h11M19 17h0" {...p} /><circle cx="16" cy="7" r="2" {...p} /><circle cx="10" cy="12" r="2" {...p} /><circle cx="17.5" cy="17" r="1.5" {...p} /></>,
		check: <><circle cx="12" cy="12" r="8.5" {...p} /><path d="m8.5 12.2 2.4 2.4 4.8-5" {...p} /></>,
		play: <><circle cx="12" cy="12" r="8.5" {...p} /><path d="M10.5 8.8v6.4l5-3.2z" {...p} /></>,
		file: <><path d="M7 3.5h7l4 4v13H7z" {...p} /><path d="M14 3.5v4h4" {...p} /></>,
		shield: <><path d="M12 3.5 19 6v5.5c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z" {...p} /><path d="m9 12 2 2 4-4" {...p} /></>,
		globe: <><circle cx="12" cy="12" r="8.5" {...p} /><path d="M3.5 12h17M12 3.5c2.5 2.5 3.5 5.5 3.5 8.5s-1 6-3.5 8.5c-2.5-2.5-3.5-5.5-3.5-8.5s1-6 3.5-8.5" {...p} /></>,
	};
	return <svg width={size} height={size} viewBox="0 0 24 24">{g[name]}</svg>;
};

export const Tile: React.FC<{kind: Kind; icon: IconName; size?: number}> = ({kind, icon, size = 56}) => (
	<div style={{width: size, height: size, borderRadius: size * 0.3, background: TILE[kind].bg, flex: 'none',
		display: 'flex', alignItems: 'center', justifyContent: 'center',
		boxShadow: 'inset 0 1px 0 rgba(255,255,255,0.45), 0 6px 16px rgba(20,20,60,0.10)'}}>
		<Icon name={icon} size={size * 0.5} color={kind === 'code' || kind === 'you' ? '#3d3d3d' : '#fff'} />
	</div>
);

export const Mono: React.FC<{children: React.ReactNode; size?: number; color?: string; style?: React.CSSProperties}> = ({children, size = 14, color = C.muted, style}) => (
	<span style={{fontFamily: FONT.mono, fontSize: size, letterSpacing: '0.1em', textTransform: 'uppercase', color, ...style}}>{children}</span>
);

export const Chip: React.FC<{children: React.ReactNode; size?: number; tone?: 'plain' | 'indigo' | 'warm'}> = ({children, size = 14, tone = 'plain'}) => (
	<span style={{fontFamily: FONT.mono, fontSize: size, whiteSpace: 'nowrap', borderRadius: 999, padding: `${size * 0.32}px ${size * 0.8}px`,
		color: tone === 'indigo' ? C.indigo800 : tone === 'warm' ? '#a5460f' : C.ink2,
		background: tone === 'indigo' ? C.indigo50 : tone === 'warm' ? '#fff6ee' : C.surface2,
		border: `1px solid ${tone === 'indigo' ? C.indigo200 : tone === 'warm' ? '#fddcce' : C.line}`}}>{children}</span>
);

export const Chevron: React.FC<{size?: number; color?: string}> = ({size = 22, color = C.indigo300}) => (
	<svg width={size} height={size} viewBox="0 0 24 24"><path d="M5 12h13M13 6.5 18.5 12 13 17.5" fill="none" stroke={color} strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" /></svg>
);

// The official logos (video/public/logos), unmodified. Sarvam's wordmark is black on light, per its guidelines.
export type Brand = 'sarvam' | 'gemini' | 'remotion';

export const Logo: React.FC<{brand: Brand; h: number}> = ({brand, h}) => {
	if (brand === 'sarvam') return <Img src={staticFile('logos/sarvam-wordmark-black.svg')} style={{height: h * 0.8, width: 'auto'}} />;
	if (brand === 'remotion') return <Img src={staticFile('logos/remotion-logo.png')} style={{height: h * 1.05, width: 'auto'}} />;
	return (
		<div style={{display: 'flex', alignItems: 'center', gap: h * 0.3}}>
			<Img src={staticFile('logos/gemini-sparkle.svg')} style={{height: h * 1.05, width: h * 1.05}} />
			<span style={{fontFamily: FONT.body, fontWeight: 500, fontSize: h, letterSpacing: '-0.01em', color: C.ink2, lineHeight: 1}}>Gemini</span>
		</div>
	);
};
