// The full map of Shruti Natok, for the README: every agent, its model, what it does, the prompt
// and code techniques that make it work, its guardrails, its cost, the loops between agents, the
// decisions the user makes and the files they share. Rendered as a still (PNG) in the Sarvam look.
// Keep it in step with the code: the numbers here are the numbers in drama/.
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {C, DotGrid, Eyebrow, FONT, Pill, POWERED, Ripple, Sparkle, SunHalo} from './brand';

export const MAP_W = 1800;
export const MAP_H = 4300;

type Kind = 'sarvam' | 'gemini' | 'remotion' | 'code' | 'you';
const KIND: Record<Kind, {bg: string; border: string; ink: string; sub: string; chip: string; label: string}> = {
	sarvam: {bg: C.card, border: C.sun, ink: C.ink, sub: C.ink2, chip: '#fff4ec', label: 'Sarvam AI'},
	gemini: {bg: C.indigo100, border: C.indigo700, ink: C.indigo950, sub: '#2b2b6b', chip: C.card, label: 'Gemini · listens'},
	remotion: {bg: C.button, border: C.button, ink: '#ffffff', sub: '#d8dbf0', chip: '#2c2f48', label: 'Remotion'},
	code: {bg: C.card, border: '#b3b3b3', ink: C.ink, sub: C.ink2, chip: C.surface2, label: 'Code'},
	you: {bg: '#fff8e6', border: '#feb12b', ink: C.ink, sub: C.ink2, chip: C.card, label: 'You'},
};

type Agent = {kind: Kind; label?: string; name: string; model?: string; cost?: string; does: string; how?: string[]; loop?: string; flex?: number};

const Card: React.FC<{a: Agent}> = ({a}) => {
	const k = KIND[a.kind];
	return (
		<div style={{flex: a.flex ?? 1, minWidth: 0, background: k.bg, border: `2px solid ${k.border}`, borderRadius: 26,
			padding: '22px 24px 20px', boxShadow: '0 10px 34px rgba(20,20,60,0.06)', display: 'flex', flexDirection: 'column', gap: 10}}>
			<div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap'}}>
				<span style={{fontFamily: FONT.mono, fontSize: 14, letterSpacing: '0.1em', textTransform: 'uppercase', whiteSpace: 'nowrap',
					color: a.kind === 'remotion' ? '#aeb4e8' : a.kind === 'gemini' ? C.indigo800 : a.kind === 'sarvam' ? '#a5460f' : C.muted}}>
					{a.label ?? k.label}
				</span>
				{a.cost ? <span style={{fontFamily: FONT.mono, fontSize: 14, color: k.ink, background: k.chip, borderRadius: 999,
					padding: '4px 11px', border: `1px solid ${a.kind === 'remotion' ? '#3d4160' : C.line}`, whiteSpace: 'nowrap'}}>{a.cost}</span> : null}
			</div>
			<div style={{fontFamily: FONT.display, fontSize: 30, fontWeight: 500, letterSpacing: '-0.02em', color: k.ink, lineHeight: 1.1}}>{a.name}</div>
			{a.model ? <div style={{fontFamily: FONT.mono, fontSize: 15, color: k.sub}}>{a.model}</div> : null}
			<div style={{fontFamily: FONT.body, fontSize: 18.5, lineHeight: 1.4, color: k.ink}}>{a.does}</div>
			{a.how?.length ? (
				<div style={{display: 'flex', flexDirection: 'column', gap: 6, marginTop: 2}}>
					{a.how.map((h, i) => (
						<div key={i} style={{display: 'flex', gap: 9, alignItems: 'flex-start', fontFamily: FONT.body, fontSize: 16, lineHeight: 1.38, color: k.sub}}>
							<span style={{marginTop: 4, flex: 'none'}}><Sparkle size={11} color={a.kind === 'remotion' ? '#aeb4e8' : a.kind === 'sarvam' ? C.sun : C.indigo500} /></span>
							<span>{h}</span>
						</div>
					))}
				</div>
			) : null}
			{a.loop ? (
				<div style={{marginTop: 'auto', paddingTop: 8, fontFamily: FONT.mono, fontSize: 14.5, color: a.kind === 'remotion' ? '#c9cdf3' : C.indigo800,
					borderTop: `1px dashed ${a.kind === 'remotion' ? '#3d4160' : C.indigo200}`}}>↺ {a.loop}</div>
			) : null}
		</div>
	);
};

const Arrow: React.FC = () => (
	<div style={{flex: 'none', alignSelf: 'center', width: 34, display: 'flex', justifyContent: 'center'}}>
		<svg width="30" height="20" viewBox="0 0 30 20"><path d="M0 10 H24 M17 3 L25 10 L17 17" fill="none" stroke={C.indigo500} strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" /></svg>
	</div>
);

const Row: React.FC<{agents: Agent[]}> = ({agents}) => (
	<div style={{display: 'flex', alignItems: 'stretch'}}>
		{agents.map((a, i) => (
			<React.Fragment key={a.name}>
				{i ? <Arrow /> : null}
				<Card a={a} />
			</React.Fragment>
		))}
	</div>
);

const Band: React.FC<{n: string; title: string; when: string; children: React.ReactNode; you?: boolean}> = ({n, title, when, children, you}) => (
	<div style={{background: you ? '#fffdf5' : C.indigo50, border: `1.5px solid ${you ? '#ffe8b7' : C.indigo200}`, borderRadius: 34, padding: '24px 26px 26px'}}>
		<div style={{display: 'flex', alignItems: 'baseline', gap: 16, marginBottom: 18}}>
			<span style={{fontFamily: FONT.mono, fontSize: 18, color: you ? '#a27224' : C.indigo800}}>{n}</span>
			<span style={{fontFamily: FONT.display, fontSize: 34, letterSpacing: '-0.02em', color: C.ink}}>{title}</span>
			<span style={{fontFamily: FONT.mono, fontSize: 15, letterSpacing: '0.08em', textTransform: 'uppercase', color: C.muted}}>{when}</span>
		</div>
		<div style={{display: 'flex', flexDirection: 'column', gap: 18}}>{children}</div>
	</div>
);

const Down: React.FC<{label: string}> = ({label}) => (
	<div style={{display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 14, height: 62}}>
		<svg width="22" height="44" viewBox="0 0 22 44"><path d="M11 0 V36 M4 29 L11 37 L18 29" fill="none" stroke={C.indigo500} strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" /></svg>
		<span style={{fontFamily: FONT.body, fontSize: 18, color: C.ink2}}>{label}</span>
	</div>
);

// ---------- the content ----------
const YOU_1: Agent[] = [
	{kind: 'you', name: 'Upload a story', does: 'Text, Word, PDF (up to 100 pages) or photos of pages, and confirm the rights.'},
	{kind: 'you', name: 'Choose the total length', does: '5, 10, 15, 30 or 60 minutes. It is shared across the episodes. The reading and planning cost is shown first.'},
];

const PLANNING: Agent[] = [
	{kind: 'sarvam', name: 'Reader', model: 'Sarvam Vision (Document AI)', cost: '₹0.50 a page', does: 'Reads scanned Bengali pages; text and Word are read for free.',
		how: ['PDFs read in batches of 20 pages', 'Up to 300,000 characters and 100 pages', 'Cost estimated from the page count before reading']},
	{kind: 'code', name: 'Splitter', cost: 'free', does: 'Turns a long story into episodes.',
		how: ['Splits at the story\'s own headings: পরিচ্ছেদ, অধ্যায়, পর্ব, numbers, "Chapter"', 'Otherwise at paragraph breaks, about 12,000 characters an episode', 'Length shared by text size, at least 5 minutes each']},
	{kind: 'sarvam', name: 'Planner', model: 'GLM 5.3 · Sarvam Token Factory', cost: '≈ ₹0.01 / 1K chars', flex: 1.5,
		does: 'Reads each whole episode and writes its story bible: genre, tone, period, characters and how each should sound, and a scene outline sized to the length.',
		how: ['The whole episode in one call, so the plan understands the story end to end', 'Strict JSON schema with closed vocabularies (genres, music, ambience, ages)', 'Scenes sized from the minutes; every scene has a purpose, beats, place and time',
			'Characters, voices and the story so far carry over between episodes', 'Chosen in a bake-off of seven models; Sarvam 105B with the schema is the fallback']},
];

const YOU_2: Agent[] = [
	{kind: 'you', name: 'See the layout', does: 'Every episode and scene with its length and its cost to make.'},
	{kind: 'you', name: 'Pick a section', does: 'One scene or a whole episode. Only that section is made.'},
	{kind: 'you', name: 'Approve the cost', does: 'One total, shown before anything runs: writing, casting (once), voicing and the retake cap.'},
];

const WRITERS: Agent[] = [
	{kind: 'sarvam', name: 'Writer', model: 'GLM 5.3 · temperature 0.6 · reasoning off', cost: '≈ ₹0.45 a scene*', flex: 1.25,
		does: 'Dramatizes the scene from the original text, in spoken (chalit) Bengali, with rough sound cues.',
		how: ['Prompt: head writer of a celebrated radio show; the original passage is in front of it', 'Quotes the source on "#" lines first, then writes: the same events, order and details',
			'At least 70% dialogue; the original\'s dialogue kept; a worked example from Kabuliwala', 'Writes for the voice: short sentences, "…" for breath, "?" so the voice rises; period words only',
			'Screenplay text, not JSON (JSON looped on whitespace); reasoning off so the 4,096-token budget goes to the scene', 'Code cleans up: unknown speakers → narrator, near-miss sound names mapped, repeats dropped'],
		loop: 'one rewrite with the checker\'s notes'},
	{kind: 'gemini', label: 'Gemini · reads', name: 'Checker', model: 'Gemini', cost: 'no Sarvam credits',
		does: 'Compares the scene with the original story.',
		how: ['Flags invented details, wrong order, unnatural or modern Bengali', 'Scores fidelity and Bengali out of 10', 'A weak scene goes back once with notes; the rewrite is kept only if it is at least half as long', 'GLM 5.3 reviews instead if Gemini is unavailable']},
	{kind: 'sarvam', name: 'Director', model: 'GLM 5.3 · acting pass', cost: '*included', flex: 1.45,
		does: 'Marks how every line is performed: the arc, then emotion, intensity, pace, volume, expressiveness, the pause before it and an acting note.',
		how: ['A director\'s 9-step method: arc, subtext, phrasing, contrast, build, continuity, the narrator as storyteller, physical states, words that carry feeling',
			'Six worked example scenes written for the prompt, checked by code against its own rules', 'Fine scales: 9 paces, 9 volumes, 8 expressiveness steps, intensity 1-5, 29 emotions',
			'Cues almost word by word, up to 10 phrases a line, with echoes; joined without the clips\' silences', 'Up to 2 performance words per line from a list of 27 (আহা, ওমা, হুম, রে, গো…)',
			'Compact pipe format, 5 lines a call, always reading the whole scene', 'Code guard: every original word kept in order; continuity smoothing except at marked turns']},
];

const CASTING: Agent[] = [
	{kind: 'sarvam', name: 'Audition lines', model: 'GLM 5.3', cost: '≈ ₹0.03', does: 'One short line per role, in character, taken from the original where it can be.',
		how: ['The narrator gets an atmospheric sentence in the story\'s tone']},
	{kind: 'code', name: 'Shortlist', cost: 'free', does: 'Four candidate voices for every role.',
		how: ['Sarvam\'s native Bengali voices first, with pitch variants for age', 'Then the best general voices of the right gender, from an earlier listening catalogue']},
	{kind: 'sarvam', name: 'Auditions', model: 'Sarvam Bulbul v4 / v3', cost: '≈ ₹0.70 a role', does: 'Every candidate reads its role\'s line. Takes are cached.'},
	{kind: 'gemini', name: 'Casting director', model: 'Gemini', cost: 'callbacks ≤ half again', flex: 1.6,
		does: 'Listens to every take, describes what it hears, scores fit, naturalness and Bengali, and calls Sarvam voices back with notes until it is satisfied.',
		how: ['Describe-then-score; 9-10 only for a voice exactly right; most takes 5-7', 'Callbacks: the same or another voice with new pitch (±0.30), pace (0.85-1.15) or expressiveness (±0.20)',
			'Up to 2 callbacks per role per round, up to 4 rounds; every lead role is tested at least once', 'Hears each new take next to the best so far; every round is logged'],
		loop: 'callbacks, ≤ 4 rounds, within the budget'},
	{kind: 'code', name: 'Cast', cost: 'free', does: 'The best overall cast, saved for every episode.',
		how: ['Weighted: lead 1.3, narrator 1.1, supporting 1.0, minor 0.8', 'One voice per role; the narrator never shares a voice', 'The winning pitch, pace and expressiveness go into every line']},
];

const STUDIO: Agent[] = [
	{kind: 'gemini', name: 'Sound director', model: 'Gemini', cost: 'no Sarvam credits', flex: 1.25,
		does: 'Listens to the library and designs each scene\'s sound, anchored to its lines.',
		how: ['Hears 11 music tracks, 5 stings and 12 ambience loops', 'Reads the scene line by line with its acting marks and what the casting director heard',
			'Music under speech stays bed or low; a cue every two or three lines at most; stings only on a real shock', 'Checked against the library; a bad plan keeps the writer\'s cues']},
	{kind: 'sarvam', name: 'Voice', model: 'Sarvam Bulbul v4 Flash (native) / v3', cost: '₹2 / 1K chars (v3 ₹3)',
		does: 'Records every line and phrase in its cast voice.',
		how: ['Marks become pace, loudness and temperature; pitch comes only from casting', 'Cached by text and settings: a change pays only for the lines that changed']},
	{kind: 'remotion', name: 'Editor and mixer', model: 'Python edit list → Remotion → ffmpeg', cost: 'free', flex: 1.2,
		does: 'Builds the timeline and mixes it as code.',
		how: ['Each voice placed in the scene\'s space: room echo, offstage lines muffled and distant', 'Breaths and sighs, gaps that follow the emotion, a faint room tone',
			'Music ducks under speech, swells between lines; ambience loops', 'Mastered to −16 LUFS with a chapter marker per scene']},
	{kind: 'gemini', name: 'Final check', model: 'Gemini', cost: 'retakes ≤ ₹0.50', flex: 1.2,
		does: 'Listens to the finished section as the audience will, with the timeline (L1…, C1…), and sends each note to who can fix it.',
		how: ['Sound director: a cue\'s level, a different sound, a cue removed or added', 'Editor: the pause before a line', 'Voice: a retake with new acting, within ₹0.50', 'At most 8 notes a round'],
		loop: 'notes applied, Remotion edits again, ≤ 2 rounds'},
];

const STATE: [string, string][] = [
	['plan.json', 'episodes, lengths, who cast'],
	['epNN/bible.json', 'story bible and scene outline'],
	['epNN/scene_K.json', 'the score: lines, acting marks, sound cues; every agent edits it'],
	['cast.json · auditions.json', 'the cast and every casting round'],
	['cache/tts', 'every voiced line, by text and settings'],
	['drama_scenes_*.mp3', 'the section, with its timeline and final-check notes'],
];

const GUARDS = [
	'Every paid step shows its cost first; the command line needs --yes',
	'A credit ledger records every Sarvam call; the app shows what is left',
	'Budgets cap the casting callbacks and the final check\'s retakes',
	'Code checks every model answer: vocabularies, the original words, one voice per role',
	'Gemini falls back across models and retries; GLM has a fallback writer',
];

export const PipelineMap: React.FC = () => (
	<AbsoluteFill style={{background: C.surface, overflow: 'hidden'}}>
		<DotGrid opacity={0.55} />
		<SunHalo x="50%" y={-230} size={1150} opacity={0.95} />
		<div style={{position: 'absolute', inset: 0, padding: '70px 64px 60px', display: 'flex', flexDirection: 'column'}}>
			<div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center', marginTop: 40, marginBottom: 34}}>
				<Ripple width={230} color={C.indigo300} />
				<div style={{marginTop: 18}}><Eyebrow size={18}>Shruti Natok · the whole system</Eyebrow></div>
				<div style={{fontFamily: FONT.display, fontSize: 68, letterSpacing: '-0.03em', color: C.ink, marginTop: 12, lineHeight: 1.05}}>
					A radio-drama company of AI agents
				</div>
				<div style={{fontFamily: FONT.body, fontSize: 22, color: C.ink2, marginTop: 14, maxWidth: 1250, lineHeight: 1.45}}>
					Who does what, with which model, the prompt and code techniques that make each agent work, the loops between them, what it costs, and the four decisions that are yours.
				</div>
				<div style={{display: 'flex', gap: 12, marginTop: 24, flexWrap: 'wrap', justifyContent: 'center'}}>
					{(['sarvam', 'gemini', 'remotion', 'code', 'you'] as Kind[]).map((k) => (
						<Pill key={k} size={18} style={{background: KIND[k].bg, color: KIND[k].ink, border: `2px solid ${KIND[k].border}`}}>{KIND[k].label}</Pill>
					))}
					<Pill size={18}>↺ a loop between agents</Pill>
				</div>
			</div>

			<Band n="01" title="You" when="once per story" you><Row agents={YOU_1} /></Band>
			<Down label="the story and its length" />
			<Band n="02" title="Planning" when="once per story"><Row agents={PLANNING} /></Band>
			<Down label="the layout: episodes, scenes, times and costs" />
			<Band n="03" title="You" when="each section" you><Row agents={YOU_2} /></Band>
			<Down label="Make this section: the producer (code) runs every agent below, behind the scenes" />
			<Band n="04" title="Writers' room" when="each scene not yet written"><Row agents={WRITERS} /></Band>
			<Down label="the score: lines with acting marks and rough sound cues" />
			<Band n="05" title="Casting" when="the first section of a story only"><Row agents={CASTING} /></Band>
			<Down label="the cast, and what the casting director heard in each voice" />
			<Band n="06" title="Studio" when="each section"><Row agents={STUDIO} /></Band>
			<Down label="ready" />

			<div style={{display: 'flex', gap: 22, alignItems: 'stretch'}}>
				<div style={{flex: 1.1, background: C.sun, borderRadius: 30, padding: '28px 32px', color: '#fff', display: 'flex', flexDirection: 'column', gap: 10}}>
					<Eyebrow color="#fff3e8" size={16}>The result</Eyebrow>
					<div style={{fontFamily: FONT.display, fontSize: 40, letterSpacing: '-0.02em'}}>Audio drama, and a video</div>
					<div style={{fontFamily: FONT.body, fontSize: 19, lineHeight: 1.45}}>An MP3 with a chapter marker per scene, played in the web app. The video (Remotion) adds the scene, captions in each speaker's colour, a title card and credits, free once voiced. The same pipeline runs from the command line for any coding agent.</div>
				</div>
				<div style={{flex: 1.2, background: C.card, border: `1.5px solid ${C.line}`, borderRadius: 30, padding: '26px 30px'}}>
					<Eyebrow size={16}>Shared state</Eyebrow>
					<div style={{display: 'flex', flexDirection: 'column', gap: 9, marginTop: 14}}>
						{STATE.map(([f, d]) => (
							<div key={f} style={{display: 'flex', gap: 14, fontSize: 17, lineHeight: 1.35}}>
								<span style={{fontFamily: FONT.mono, color: C.indigo800, flex: 'none', width: 250}}>{f}</span>
								<span style={{fontFamily: FONT.body, color: C.ink2}}>{d}</span>
							</div>
						))}
					</div>
				</div>
				<div style={{flex: 1.1, background: C.card, border: `1.5px solid ${C.line}`, borderRadius: 30, padding: '26px 30px'}}>
					<Eyebrow size={16}>Guardrails</Eyebrow>
					<div style={{display: 'flex', flexDirection: 'column', gap: 9, marginTop: 14}}>
						{GUARDS.map((g) => (
							<div key={g} style={{display: 'flex', gap: 10, fontFamily: FONT.body, fontSize: 17, lineHeight: 1.38, color: C.ink2}}>
								<span style={{marginTop: 4, flex: 'none'}}><Sparkle size={11} color={C.indigo500} /></span><span>{g}</span>
							</div>
						))}
					</div>
				</div>
			</div>
			<div style={{marginTop: 'auto', display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingTop: 30,
				fontFamily: FONT.body, fontSize: 16, color: C.muted}}>
				<span>* The writer, checker and director together cost about ₹0.45 a scene. Gemini calls are not paid from Sarvam credits.</span>
				<span>Shruti Natok · {POWERED}</span>
			</div>
		</div>
	</AbsoluteFill>
);
