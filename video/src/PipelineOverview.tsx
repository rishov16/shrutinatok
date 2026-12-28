// The README's "How it works" picture: the whole pipeline on one quiet line, in the Sarvam look, with the
// real logos of what powers each stage. Logos are the official files (video/public/logos), unmodified;
// Sarvam's wordmark is used black on light, as its brand guidelines ask.
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {C, FONT, SunHalo} from './brand';
import {Brand, IconName, Kind, Logo, Mono, Tile} from './diagram';

export const OVERVIEW_W = 2200;
export const OVERVIEW_H = 1000;

type Stage = {n: string; title: string; text: string; by: Brand[]; loop?: string};

const STAGES: Stage[] = [
	{n: '01', title: 'Plan', text: 'Every scene, sized to your length', by: ['sarvam', 'gemini']},
	{n: '02', title: 'Write & direct', text: 'From the original, every phrase cued', by: ['gemini']},
	{n: '03', title: 'Cast & sound', text: 'Auditions once; Bimal narrates', by: ['sarvam', 'gemini'], loop: 'callbacks'},
	{n: '04', title: 'Voice & edit', text: 'Every phrase voiced, mixed as code', by: ['sarvam', 'remotion']},
	{n: '05', title: 'Final check', text: 'Measured against Hindi and Odia, then heard', by: ['sarvam', 'gemini'], loop: 'notes, edited again'},
];

// Layout: everything sits on fixed lines so the five stages read as one row.
const RAIL_Y = 420;
const END_L = 130, END_R = OVERVIEW_W - 130;          // the story and the drama, at the ends of the rail
const S0 = 470, S1 = OVERVIEW_W - 470;                 // the five stages, evenly between
const sx = (i: number) => S0 + ((S1 - S0) * i) / (STAGES.length - 1);
const TITLE_Y = RAIL_Y + 82, TEXT_Y = TITLE_Y + 60, LOGO_Y = TEXT_Y + 104, LOOP_Y = LOGO_Y + 62;

const At: React.FC<{x: number; y: number; w: number; children: React.ReactNode}> = ({x, y, w, children}) => (
	<div style={{position: 'absolute', left: x - w / 2, width: w, top: y, display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center'}}>
		{children}
	</div>
);

const Circle: React.FC<{n: string}> = ({n}) => (
	<div style={{width: 96, height: 96, borderRadius: 48, background: C.card, border: `1.5px solid ${C.indigo200}`,
		display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 16px 36px rgba(20,20,60,0.08)'}}>
		<Mono size={28} color={C.indigo800} style={{letterSpacing: 0}}>{n}</Mono>
	</div>
);

const End: React.FC<{x: number; kind: Kind; icon: IconName; title: string; text: string}> = ({x, kind, icon, title, text}) => (
	<>
		<At x={x} y={RAIL_Y - 48} w={220}><Tile kind={kind} icon={icon} size={96} /></At>
		<At x={x} y={TITLE_Y} w={240}><div style={{fontFamily: FONT.display, fontSize: 38, letterSpacing: '-0.03em', color: C.ink, whiteSpace: 'nowrap'}}>{title}</div></At>
		<At x={x} y={TEXT_Y} w={220}><div style={{fontFamily: FONT.body, fontSize: 23, lineHeight: 1.4, color: C.muted}}>{text}</div></At>
	</>
);

const Loop: React.FC<{label: string}> = ({label}) => (
	<div style={{display: 'flex', alignItems: 'center', gap: 8, fontFamily: FONT.body, fontSize: 21, color: C.indigo800}}>
		<svg width="21" height="21" viewBox="0 0 24 24"><path d="M19 12a7 7 0 1 1-2.1-5M19 4v4h-4" fill="none" stroke={C.indigo500} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" /></svg>
		{label}
	</div>
);

export const PipelineOverview: React.FC = () => (
	<AbsoluteFill style={{background: C.surface, overflow: 'hidden'}}>
		<SunHalo x="50%" y={-320} size={1000} opacity={0.75} />
		<div style={{position: 'absolute', top: 96, left: 0, right: 0, textAlign: 'center'}}>
			<Mono size={22} color={C.indigo900}>How it works</Mono>
			<div style={{fontFamily: FONT.display, fontSize: 80, letterSpacing: '-0.035em', color: C.ink, marginTop: 18, lineHeight: 1.04}}>
				From a Bengali story to a directed audio drama
			</div>
		</div>

		{/* the rail, from the story to the drama */}
		<div style={{position: 'absolute', top: RAIL_Y - 1, left: END_L, width: END_R - END_L, height: 2, borderRadius: 2,
			background: `linear-gradient(90deg, ${C.indigo300}, ${C.sunSoft} 50%, ${C.indigo300})`, opacity: 0.6}} />
		{/* the one decision: you choose a section */}
		<div style={{position: 'absolute', top: RAIL_Y - 22, left: (sx(0) + sx(1)) / 2 - 80, width: 160, display: 'flex', justifyContent: 'center'}}>
			<span style={{fontFamily: FONT.body, fontSize: 20, color: '#8a5d12', background: '#fff8e6', border: '1px solid #ffcb79',
				borderRadius: 999, padding: '9px 18px', whiteSpace: 'nowrap', boxShadow: '0 8px 20px rgba(162,114,36,0.12)'}}>you choose</span>
		</div>

		<End x={END_L} kind="remotion" icon="story" title="Your story" text="Text, PDF or photos" />
		{STAGES.map((s, i) => (
			<React.Fragment key={s.n}>
				<At x={sx(i)} y={RAIL_Y - 48} w={120}><Circle n={s.n} /></At>
				<At x={sx(i)} y={TITLE_Y} w={280}>
					<div style={{fontFamily: FONT.display, fontSize: 40, letterSpacing: '-0.03em', color: C.ink, whiteSpace: 'nowrap'}}>{s.title}</div>
				</At>
				<At x={sx(i)} y={TEXT_Y} w={240}>
					<div style={{fontFamily: FONT.body, fontSize: 23, lineHeight: 1.4, color: C.muted}}>{s.text}</div>
				</At>
				<At x={sx(i)} y={LOGO_Y} w={280}>
					<div style={{display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 14, height: 34}}>
						{s.by.map((b, j) => (
							<React.Fragment key={b}>
								{j ? <div style={{width: 1, height: 24, background: C.line}} /> : null}
								<Logo brand={b} h={b === 'remotion' ? 25 : 22} />
							</React.Fragment>
						))}
					</div>
				</At>
				{s.loop ? <At x={sx(i)} y={LOOP_Y} w={280}><Loop label={s.loop} /></At> : null}
			</React.Fragment>
		))}
		<End x={END_R} kind="result" icon="play" title="Audio drama" text="MP3 with chapters, and a video" />

		{/* built with */}
		<div style={{position: 'absolute', left: 0, right: 0, bottom: 64, display: 'flex', alignItems: 'flex-end', justifyContent: 'center', gap: 120}}>
			{([['sarvam', 'Vision · Bulbul · Sarvam 105B', 40], ['gemini', 'plans · writes · listens', 34], ['remotion', 'edits and renders', 42]] as [Brand, string, number][]).map(([b, cap, h]) => (
				<div key={b} style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 14}}>
					<Logo brand={b} h={h} />
					<Mono size={16}>{cap}</Mono>
				</div>
			))}
		</div>
	</AbsoluteFill>
);
