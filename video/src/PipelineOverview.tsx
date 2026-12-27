// The README's "How it works" picture: the whole pipeline in one horizontal line, in the Sarvam look.
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {C, DotGrid, FONT, SunHalo} from './brand';
import {Chevron, Chip, IconName, Kind, Mono, TILE, Tile} from './diagram';

export const OVERVIEW_W = 2400;
export const OVERVIEW_H = 900;

type Stage = {n: string; title: string; text: string; tiles: [Kind, IconName][]; chips: string[]; loop?: string};
const STAGES: Stage[] = [
	{n: '01', title: 'Plan', text: 'Read the upload, split it into episodes, plan every scene to the length you choose',
		tiles: [['sarvam', 'read'], ['gemini', 'plan']], chips: ['Sarvam Vision', 'Gemini']},
	{n: '02', title: 'Write and direct', text: 'One pass, from the original: every phrase cued almost word by word, with sound',
		tiles: [['gemini', 'write']], chips: ['Gemini']},
	{n: '03', title: 'Cast and sound', text: 'Auditions, once per story; the sound designed by ear for every scene',
		tiles: [['gemini', 'mic'], ['gemini', 'music']], chips: ['Bulbul auditions', 'Gemini listens'], loop: 'callbacks until it is satisfied'},
	{n: '04', title: 'Voice and edit', text: 'Every phrase voiced, placed in the scene\'s space, mixed and mastered as code',
		tiles: [['sarvam', 'wave'], ['remotion', 'edit']], chips: ['Sarvam Bulbul', 'Remotion']},
	{n: '05', title: 'Final check', text: 'Compares the mix with an English reference; notes go to sound, edit, voice or Bimal',
		tiles: [['sarvam', 'globe'], ['gemini', 'check']], chips: ['Girish reference', 'Gemini listens'], loop: 'notes applied, edited again'},
];

const Node: React.FC<{kind: Kind; icon: IconName; title: string; sub: string}> = ({kind, icon, title, sub}) => (
	<div style={{width: 176, display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center', gap: 14, flex: 'none'}}>
		<Tile kind={kind} icon={icon} size={84} />
		<div style={{fontFamily: FONT.display, fontSize: 28, letterSpacing: '-0.02em', color: C.ink, lineHeight: 1.1}}>{title}</div>
		<div style={{fontFamily: FONT.body, fontSize: 17, color: C.muted, lineHeight: 1.35}}>{sub}</div>
	</div>
);

const Card: React.FC<{s: Stage}> = ({s}) => (
	<div style={{position: 'relative', flex: 1, minWidth: 0}}>
		<div style={{background: C.card, border: `1px solid ${C.line}`, borderRadius: 30, padding: '28px 28px 26px',
			boxShadow: '0 20px 50px rgba(20,20,60,0.07)', display: 'flex', flexDirection: 'column', gap: 16, height: 430}}>
			<div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
				<div style={{display: 'flex', gap: 10}}>{s.tiles.map(([k, i], j) => <Tile key={j} kind={k} icon={i} size={58} />)}</div>
				<Mono size={20} color={C.indigo300}>{s.n}</Mono>
			</div>
			<div style={{fontFamily: FONT.display, fontSize: 34, letterSpacing: '-0.025em', color: C.ink, lineHeight: 1.08, marginTop: 6, minHeight: 74}}>{s.title}</div>
			<div style={{fontFamily: FONT.body, fontSize: 18.5, lineHeight: 1.5, color: C.ink2}}>{s.text}</div>
			<div style={{marginTop: 'auto', display: 'flex', flexWrap: 'wrap', gap: 8}}>
				{s.chips.map((c) => <Chip key={c} size={14} tone={c.includes('Gemini') ? 'indigo' : c.includes('Remotion') ? 'plain' : 'warm'}>{c}</Chip>)}
			</div>
		</div>
		{s.loop ? (
			<div style={{position: 'absolute', left: 0, right: 0, top: 448, display: 'flex', justifyContent: 'center'}}>
				<span style={{display: 'inline-flex', alignItems: 'center', gap: 8, fontFamily: FONT.body, fontSize: 16, color: C.indigo800,
					background: C.indigo50, border: `1px solid ${C.indigo200}`, borderRadius: 999, padding: '7px 16px'}}>
					<svg width="16" height="16" viewBox="0 0 24 24"><path d="M19 12a7 7 0 1 1-2.1-5M19 4v4h-4" fill="none" stroke={C.indigo700} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" /></svg>
					{s.loop}
				</span>
			</div>
		) : null}
	</div>
);

const Link: React.FC = () => (
	<div style={{flex: 'none', width: 40, display: 'flex', alignItems: 'center', justifyContent: 'center', alignSelf: 'center', marginTop: -40}}>
		<Chevron size={30} color={C.indigo300} />
	</div>
);

export const PipelineOverview: React.FC = () => (
	<AbsoluteFill style={{background: C.surface, overflow: 'hidden'}}>
		<DotGrid opacity={0.45} />
		<SunHalo x="50%" y={-260} size={1000} opacity={0.9} />
		<div style={{position: 'absolute', inset: 0, padding: '80px 70px 52px', display: 'flex', flexDirection: 'column'}}>
			<div style={{textAlign: 'center', marginBottom: 56}}>
				<Mono size={18} color={C.indigo900}>How it works</Mono>
				<div style={{fontFamily: FONT.display, fontSize: 64, letterSpacing: '-0.03em', color: C.ink, marginTop: 14, lineHeight: 1.05}}>
					From a Bengali story to a directed audio drama
				</div>
			</div>
			<div style={{display: 'flex', alignItems: 'flex-start'}}>
				<div style={{alignSelf: 'center', marginTop: -40}}><Node kind="remotion" icon="story" title="Your story" sub="text, PDF or photos of pages" /></div>
				<Link />
				<Card s={STAGES[0]} />
				<Link />
				<div style={{alignSelf: 'center', marginTop: -40}}><Node kind="you" icon="choose" title="You choose" sub="a scene or an episode, and approve the cost" /></div>
				<Link />
				{STAGES.slice(1).map((s, i) => (
					<React.Fragment key={s.n}>
						{i ? <Link /> : null}
						<Card s={s} />
					</React.Fragment>
				))}
				<Link />
				<div style={{alignSelf: 'center', marginTop: -40}}><Node kind="result" icon="play" title="Audio drama" sub="MP3 with chapters, and a video" /></div>
			</div>
			<div style={{marginTop: 'auto', display: 'flex', justifyContent: 'center', gap: 34, alignItems: 'center'}}>
				{(['sarvam', 'gemini', 'remotion', 'you'] as Kind[]).map((k) => (
					<div key={k} style={{display: 'flex', alignItems: 'center', gap: 10}}>
						<div style={{width: 22, height: 22, borderRadius: 7, background: TILE[k].bg}} />
						<span style={{fontFamily: FONT.body, fontSize: 18, color: C.ink2}}>
							{k === 'sarvam' ? 'Sarvam AI' : k === 'gemini' ? 'Gemini' : k === 'remotion' ? 'Remotion' : 'Your decisions'}
						</span>
					</div>
				))}
			</div>
		</div>
	</AbsoluteFill>
);
