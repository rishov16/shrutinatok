// The full map of Shruti Natok, for the README: every agent, its model, what it does, the prompt and
// code techniques that make it work, its cost, the loops between agents, the decisions that are the
// user's and the files the agents share. Rendered as a still in the Sarvam look. Keep it in step with
// the code: the numbers here are the numbers in drama/.
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {C, DotGrid, FONT, POWERED, SunHalo} from './brand';
import {Chevron, Chip, IconName, Kind, Logo, Mono, TILE, Tile} from './diagram';

export const MAP_W = 1800;
export const MAP_H = 3990;

type Agent = {kind: Kind; icon: IconName; name: string; model?: string; cost?: string; does: string; how?: string[]; loop?: string; flex?: number};

const Card: React.FC<{a: Agent}> = ({a}) => (
	<div style={{flex: a.flex ?? 1, minWidth: 0, background: C.card, border: `1px solid ${C.line}`, borderRadius: 28,
		padding: '24px 26px 22px', boxShadow: '0 14px 40px rgba(20,20,60,0.06)', display: 'flex', flexDirection: 'column', gap: 12}}>
		<div style={{display: 'flex', alignItems: 'center', gap: 14}}>
			<Tile kind={a.kind} icon={a.icon} size={52} />
			<div style={{display: 'flex', flexDirection: 'column', gap: 4, minWidth: 0}}>
				{a.kind === 'sarvam' || a.kind === 'gemini' || a.kind === 'remotion'
					? <div style={{height: 18, display: 'flex', alignItems: 'center'}}><Logo brand={a.kind} h={a.kind === 'remotion' ? 18 : 16} /></div>
					: <Mono size={12.5} color={TILE[a.kind].ink} style={{whiteSpace: 'nowrap'}}>{TILE[a.kind].label}</Mono>}
				<div style={{fontFamily: FONT.display, fontSize: 27, letterSpacing: '-0.02em', color: C.ink, lineHeight: 1.1}}>{a.name}</div>
			</div>
		</div>
		{a.model || a.cost ? (
			<div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10, flexWrap: 'wrap'}}>
				<span style={{fontFamily: FONT.mono, fontSize: 14, color: C.muted}}>{a.model ?? ''}</span>
				{a.cost ? <Chip size={13} tone={a.kind === 'gemini' ? 'indigo' : a.kind === 'sarvam' ? 'warm' : 'plain'}>{a.cost}</Chip> : null}
			</div>
		) : null}
		<div style={{fontFamily: FONT.body, fontSize: 18, lineHeight: 1.45, color: C.ink}}>{a.does}</div>
		{a.how?.length ? (
			<div style={{display: 'flex', flexDirection: 'column', borderTop: `1px solid ${C.line}`, marginTop: 2}}>
				{a.how.map((h, i) => (
					<div key={i} style={{display: 'flex', gap: 12, alignItems: 'baseline', padding: '8px 0', borderBottom: i < a.how!.length - 1 ? `1px solid ${C.surface2}` : 'none'}}>
						<span style={{fontFamily: FONT.mono, fontSize: 12, color: C.indigo300, flex: 'none', width: 18}}>{String(i + 1).padStart(2, '0')}</span>
						<span style={{fontFamily: FONT.body, fontSize: 15.5, lineHeight: 1.42, color: C.ink2}}>{h}</span>
					</div>
				))}
			</div>
		) : null}
		{a.loop ? (
			<div style={{marginTop: 'auto', paddingTop: 6}}>
				<span style={{display: 'inline-flex', alignItems: 'center', gap: 8, fontFamily: FONT.body, fontSize: 14.5, color: C.indigo800,
					background: C.indigo50, border: `1px solid ${C.indigo200}`, borderRadius: 999, padding: '6px 14px'}}>
					<svg width="14" height="14" viewBox="0 0 24 24"><path d="M19 12a7 7 0 1 1-2.1-5M19 4v4h-4" fill="none" stroke={C.indigo700} strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" /></svg>
					{a.loop}
				</span>
			</div>
		) : null}
	</div>
);

const Row: React.FC<{agents: Agent[]}> = ({agents}) => (
	<div style={{display: 'flex', alignItems: 'stretch'}}>
		{agents.map((a, i) => (
			<React.Fragment key={a.name}>
				{i ? <div style={{flex: 'none', width: 34, display: 'flex', alignItems: 'center', justifyContent: 'center'}}><Chevron size={24} /></div> : null}
				<Card a={a} />
			</React.Fragment>
		))}
	</div>
);

const Stage: React.FC<{n: string; title: string; when: string; children: React.ReactNode; last?: boolean; you?: boolean}> = ({n, title, when, children, last, you}) => (
	<div style={{display: 'flex', gap: 28}}>
		{/* the rail: the stage number on a line that runs from the sun's orange to indigo */}
		<div style={{width: 64, flex: 'none', display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
			<div style={{width: 52, height: 52, borderRadius: 26, background: you ? '#fff8e6' : C.card, border: `1px solid ${you ? '#ffcb79' : C.indigo200}`,
				display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 6px 18px rgba(20,20,60,0.06)'}}>
				<Mono size={15} color={you ? '#a27224' : C.indigo800} style={{letterSpacing: 0}}>{n}</Mono>
			</div>
			{last ? null : <div style={{flex: 1, width: 2, marginTop: 8, borderRadius: 2, background: `linear-gradient(${C.sunSoft}, ${C.indigo300})`, opacity: 0.6}} />}
		</div>
		<div style={{flex: 1, minWidth: 0, paddingBottom: last ? 0 : 44}}>
			<div style={{display: 'flex', alignItems: 'baseline', gap: 16, marginBottom: 18, marginTop: 6}}>
				<span style={{fontFamily: FONT.display, fontSize: 38, letterSpacing: '-0.025em', color: C.ink}}>{title}</span>
				<Mono size={13.5}>{when}</Mono>
			</div>
			{children}
		</div>
	</div>
);

// ---------- the content ----------
const YOU_1: Agent[] = [
	{kind: 'you', icon: 'story', name: 'Upload a story', does: 'Text, Word, PDF (up to 100 pages) or photos of pages, and confirm the rights.'},
	{kind: 'you', icon: 'choose', name: 'Choose the total length', does: '5 to 60 minutes, shared across the episodes. The reading and planning cost is shown first.'},
];

const PLANNING: Agent[] = [
	{kind: 'sarvam', icon: 'read', name: 'Reader', model: 'Sarvam Vision · Document AI', cost: '₹0.50 a page',
		does: 'Reads scanned Bengali pages; text and Word are read free.',
		how: ['PDFs read in batches of 20 pages', 'Up to 300,000 characters and 100 pages', 'Cost shown from the page count before reading']},
	{kind: 'code', icon: 'split', name: 'Splitter', cost: 'free', does: 'Turns a long story into episodes.',
		how: ['At the story\'s own headings: পরিচ্ছেদ, অধ্যায়, পর্ব, numbers', 'Otherwise at paragraph breaks, about 12,000 characters each', 'Length shared by text size, at least 5 minutes each']},
	{kind: 'gemini', icon: 'plan', name: 'Planner', model: 'Gemini · JSON story bible', cost: 'no Sarvam credits', flex: 1.45,
		does: 'Reads each whole episode and writes its story bible: tone, period, characters and how each should sound, and a scene outline sized to the length.',
		how: ['The whole episode in one call, understood end to end', 'Closed vocabularies for genre, music, ambience and ages', 'Characters, voices and the story so far carry over between episodes', 'Sarvam 105B, then GLM 5.3, stand by']},
];

const YOU_2: Agent[] = [
	{kind: 'you', icon: 'plan', name: 'See the layout', does: 'Every episode and scene, with its length and its cost to make.'},
	{kind: 'you', icon: 'choose', name: 'Pick a section', does: 'One scene or a whole episode. Only that section is made.'},
	{kind: 'you', icon: 'check', name: 'Approve the cost', does: 'One total, shown before anything runs: writing, casting (once), voicing and the retake cap.'},
];

const WRITING: Agent[] = [
	{kind: 'gemini', icon: 'write', name: 'Writer-director', model: 'Gemini · temperature 0.6', cost: 'no Sarvam credits', flex: 2.1,
		does: 'Writes each scene from the original and directs every phrase in the same pass: the words, their performance and the scene\'s sound.',
		how: ['Thinks over the original passage first: the same events, order and key lines, in spoken Bengali',
			'A director\'s nine-step method: arc, subtext, phrasing, echoes, contrast, build and release, continuity, narrator, physical states',
			'Cues almost word by word: up to 10 phrases a line, 29 emotions, 9 paces, 9 volumes, 8 expressiveness steps, intensity 1-5',
			'Six worked example scenes, checked by code against the rules they teach',
			'Sarvam 105B stands by: it plans with reasoning, then writes with its whole output budget']},
	{kind: 'code', icon: 'file', name: 'The score', cost: 'free', does: 'Saved as one file per scene that every later agent reads and edits.',
		how: ['Lines, phrases, acting marks and sound cues', 'Speakers and sounds checked against the cast and the library', 'Continuity smoothed, except at marked turns']},
];

const CASTING: Agent[] = [
	{kind: 'sarvam', icon: 'write', name: 'Audition lines', model: 'Sarvam 105B · reasoning on', cost: '≈ ₹0.03', does: 'One short line per character, in character, from the original where possible. The narrator is always Bimal.'},
	{kind: 'sarvam', icon: 'mic', name: 'Auditions', model: 'Sarvam Bulbul v4 / v3', cost: '≈ ₹1.40 a lead',
		does: 'The candidates the casting director chose read each role\'s line.', how: ['8 takes for a lead, 5 supporting, 3 minor', 'Native Bengali voices and every Bulbul v3 voice, with pitch variants']},
	{kind: 'gemini', icon: 'ear', name: 'Casting director', model: 'Gemini · listens', cost: 'callbacks ≤ half again', flex: 1.55,
		does: 'Writes a casting brief per character, picks candidates from the whole catalogue, hears every take against the brief, and calls voices back until it is satisfied.',
		how: ['9-10 only for a voice exactly right; most takes 5-7', 'Callbacks: new pitch (±0.30), pace (0.85-1.15) or expressiveness (±0.20), or another voice', 'Up to 2 callbacks per role a round, up to 4 rounds'],
		loop: 'callbacks until satisfied'},
	{kind: 'code', icon: 'check', name: 'Cast', cost: 'free', does: 'The best overall cast, kept for every episode.',
		how: ['The narrator is always Sarvam\'s Bimal; no character may use that voice', 'One voice per role; winning settings go into every line']},
];

const STUDIO: Agent[] = [  // first row: sound, voice, edit; second row: the reference and the final check
	{kind: 'gemini', icon: 'music', name: 'Sound director', model: 'Gemini · listens', cost: 'no Sarvam credits',
		does: 'Listens to the library and designs each scene\'s sound, anchored to its lines.',
		how: ['Hears 11 music tracks, 5 stings and 12 ambiences', 'Music under speech stays bed or low', 'Checked against the library before use']},
	{kind: 'sarvam', icon: 'wave', name: 'Voice', model: 'Sarvam Bulbul v4 Flash / v3', cost: '₹2 / 1K chars',
		does: 'Records every phrase in its cast voice.', how: ['Marks become pace, loudness and expressiveness', 'Cached: a change pays only for what changed']},
	{kind: 'remotion', icon: 'edit', name: 'Editor and mixer', model: 'Edit list → Remotion → ffmpeg', cost: 'free',
		does: 'Builds the timeline and mixes it as code.',
		how: ['Each voice placed in the scene\'s space; phrases joined like one breath', 'Music ducks under speech and swells between lines', 'Mastered to −16 LUFS, a chapter per scene']},
	{kind: 'sarvam', icon: 'globe', name: 'References', model: 'Gemini translates · Bulbul v4 storytellers', cost: '≈ ₹5 a section, once',
		does: 'The same lines in Hindi and Odia, the languages closest to Bengali, performed by expressive storytellers.',
		how: ['Shubh (Hindi, dramatic) and Barsha (Odia, stories)', 'Translated by Gemini with context; Sarvam Translate stands by', 'Numbered like the timeline; cached']},
	{kind: 'code', icon: 'wave', name: 'Measured check', model: 'pitch · loudness · rate, in code', cost: 'within ₹0.50',
		does: 'Measures every line against the references and re-voices the flat or overdone ones.',
		how: ['Each line against its own speaker, so languages compare', 'New settings computed from the gap; re-measured, ≤ 2 tries', 'Catches a voice that is flat throughout']},
	{kind: 'gemini', icon: 'check', name: 'Final check', model: 'Gemini · listens', cost: 'retakes, narration ≤ ₹0.50', flex: 1.15,
		does: 'Hears the Hindi reference and the mix, with the measurements, and sends each note to who can fix it.',
		how: ['Sound: a cue\'s level, swap, removal or addition', 'Editor: the pause before a line', 'Voice: settings to match the reference\'s feeling', 'Narrator: a line still short after one retake is told by Bimal'],
		loop: 'notes applied, edited again, ≤ 2 rounds'},
];

const STATE: [string, string][] = [
	['plan.json', 'episodes, lengths, who cast'],
	['epNN/bible.json', 'story bible and scene outline'],
	['epNN/scene_K.json', 'the score: every agent edits it'],
	['cast.json', 'the cast and every casting round'],
	['cache/tts', 'every voiced phrase'],
	['drama_scenes_*.mp3', 'the section, timeline, notes'],
];

const GUARDS = [
	'Every paid step shows its cost first; the command line needs --yes',
	'A ledger records every Sarvam call; the app shows what is left',
	'Budgets cap casting callbacks and final-check retakes',
	'Code checks every model answer against the cast and the library',
];

export const PipelineMap: React.FC = () => (
	<AbsoluteFill style={{background: C.surface, overflow: 'hidden'}}>
		<DotGrid opacity={0.4} />
		<SunHalo x="50%" y={-240} size={1100} opacity={0.9} />
		<div style={{position: 'absolute', inset: 0, padding: '96px 72px 56px', display: 'flex', flexDirection: 'column'}}>
			<div style={{textAlign: 'center', marginTop: 40, marginBottom: 64}}>
				<Mono size={17} color={C.indigo900}>Shruti Natok · the agents</Mono>
				<div style={{fontFamily: FONT.display, fontSize: 70, letterSpacing: '-0.035em', color: C.ink, marginTop: 16, lineHeight: 1.04}}>
					A radio-drama company of AI agents
				</div>
				<div style={{fontFamily: FONT.body, fontSize: 22, color: C.ink2, margin: '18px auto 0', maxWidth: 1150, lineHeight: 1.5}}>
					Who does what, with which model, the techniques that make each agent work, the loops between them, what it costs, and the decisions that are yours.
				</div>
				<div style={{display: 'flex', gap: 56, justifyContent: 'center', alignItems: 'center', marginTop: 34}}>
					<Logo brand="sarvam" h={28} /><Logo brand="gemini" h={26} /><Logo brand="remotion" h={30} />
					{(['code', 'you'] as Kind[]).map((k) => (
						<div key={k} style={{display: 'flex', alignItems: 'center', gap: 10}}>
							<div style={{width: 20, height: 20, borderRadius: 6, background: TILE[k].bg}} />
							<span style={{fontFamily: FONT.body, fontSize: 18, color: C.ink2}}>{TILE[k].label}</span>
						</div>
					))}
				</div>
			</div>

			<Stage n="01" title="You" when="once per story" you><Row agents={YOU_1} /></Stage>
			<Stage n="02" title="Planning" when="once per story"><Row agents={PLANNING} /></Stage>
			<Stage n="03" title="You" when="each section" you><Row agents={YOU_2} /></Stage>
			<Stage n="04" title="Writing and directing" when="each scene not yet written"><Row agents={WRITING} /></Stage>
			<Stage n="05" title="Casting" when="the first section of a story"><Row agents={CASTING} /></Stage>
			<Stage n="06" title="Studio" when="each section" last>
				<div style={{display: 'flex', flexDirection: 'column', gap: 22}}>
					<Row agents={STUDIO.slice(0, 3)} />
					<Row agents={STUDIO.slice(3)} />
				</div>
			</Stage>

			<div style={{display: 'flex', gap: 22, alignItems: 'stretch', marginTop: 56}}>
				<div style={{flex: 1.05, background: 'linear-gradient(140deg, #ffb053 0%, #f9730c 60%, #e6651b 100%)', borderRadius: 30, padding: '30px 34px',
					color: '#fff', display: 'flex', flexDirection: 'column', gap: 12, boxShadow: '0 20px 50px rgba(233,108,47,0.25)'}}>
					<Mono size={14} color="#fff3e8">The result</Mono>
					<div style={{fontFamily: FONT.display, fontSize: 40, letterSpacing: '-0.025em', lineHeight: 1.05}}>An audio drama, and a video</div>
					<div style={{fontFamily: FONT.body, fontSize: 18.5, lineHeight: 1.5, opacity: 0.95}}>An MP3 with a chapter per scene, played in the web app. The video adds the scene, captions and credits, free once voiced. The same pipeline runs from the command line for any coding agent.</div>
				</div>
				<div style={{flex: 1.15, background: C.card, border: `1px solid ${C.line}`, borderRadius: 30, padding: '28px 32px'}}>
					<Mono size={14} color={C.indigo900}>Shared state</Mono>
					<div style={{display: 'flex', flexDirection: 'column', marginTop: 12}}>
						{STATE.map(([f, d], i) => (
							<div key={f} style={{display: 'flex', gap: 14, padding: '8px 0', borderBottom: i < STATE.length - 1 ? `1px solid ${C.surface2}` : 'none'}}>
								<span style={{fontFamily: FONT.mono, fontSize: 14.5, color: C.indigo800, flex: 'none', width: 205}}>{f}</span>
								<span style={{fontFamily: FONT.body, fontSize: 16, color: C.ink2}}>{d}</span>
							</div>
						))}
					</div>
				</div>
				<div style={{flex: 1, background: C.card, border: `1px solid ${C.line}`, borderRadius: 30, padding: '28px 32px'}}>
					<Mono size={14} color={C.indigo900}>Guardrails</Mono>
					<div style={{display: 'flex', flexDirection: 'column', marginTop: 12}}>
						{GUARDS.map((g, i) => (
							<div key={g} style={{display: 'flex', gap: 12, padding: '8px 0', borderBottom: i < GUARDS.length - 1 ? `1px solid ${C.surface2}` : 'none'}}>
								<span style={{fontFamily: FONT.mono, fontSize: 12, color: C.indigo300, flex: 'none', width: 18, marginTop: 3}}>{String(i + 1).padStart(2, '0')}</span>
								<span style={{fontFamily: FONT.body, fontSize: 16, lineHeight: 1.42, color: C.ink2}}>{g}</span>
							</div>
						))}
					</div>
				</div>
			</div>
			<div style={{marginTop: 'auto', display: 'flex', justifyContent: 'space-between', paddingTop: 30, fontFamily: FONT.body, fontSize: 15.5, color: C.muted}}>
				<span>Costs are estimates, shown before anything runs. Gemini calls are not paid from Sarvam credits.</span>
				<span>Shruti Natok · {POWERED}</span>
			</div>
		</div>
	</AbsoluteFill>
);
