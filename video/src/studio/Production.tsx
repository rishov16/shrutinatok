// The control room. Remotion Studio's props panel drives the pipeline (tools/studio_server.py):
// raise a run counter by 1 to approve ONE paid run of that stage. Results appear here: stage
// status and costs, the script with acting marks, and every voiced line as a track.
import React from 'react';
import {AbsoluteFill, CalculateMetadataFunction, useCurrentFrame} from 'remotion';
import {C, FONT} from '../brand';
import {z} from 'zod';
import {Tracks} from './Tracks';

const fontFamily = `${FONT.body}, ${FONT.bn}`;
const API = 'http://localhost:8765';
const FPS = 30;

export const productionSchema = z.object({
	project: z.string(),
	scene: z.number().int().min(1).max(10),
	lines: z.number().int().min(2).max(20),
	runWrite: z.number().int().min(0),
	runAct: z.number().int().min(0),
	runVoice: z.number().int().min(0),
	costCap: z.number().min(0).max(10),
	state: z.any().optional(),
});
type Props = z.infer<typeof productionSchema>;

export const calculateProductionMetadata: CalculateMetadataFunction<Props> = async ({props}) => {
	const base = {project: props.project, scene: props.scene, lines: props.lines};
	const q = new URLSearchParams({project: base.project, scene: String(base.scene), lines: String(base.lines)});
	let state: any;
	try {
		state = await (await fetch(`${API}/api?${q}`)).json();
		const runs: Record<string, number> = {write: props.runWrite, act: props.runAct, voice: props.runVoice};
		for (const stage of ['write', 'act', 'voice']) {
			const s = state.stages?.[stage];
			if (s && !s.done && s.ready && runs[stage] > s.used) {
				state = await (await fetch(`${API}/api`, {
					method: 'POST',
					body: JSON.stringify({...base, stage, run: runs[stage], cap: props.costCap}),
				})).json();
			}
		}
	} catch (e) {
		state = {error: `Pipeline server not reachable at ${API}. Start it: .venv/bin/python tools/studio_server.py`};
	}
	const dur = state?.edl ? Math.ceil(state.edl.duration * FPS) : FPS * 10;
	return {props: {...props, state}, durationInFrames: dur, fps: FPS};
};

const red = C.indigo700;
const STAGE_NAMES: Record<string, string> = {write: 'Write + check (GLM 5.3, Gemini)', act: 'Act (GLM 5.3)', voice: 'Voice + edit (Bulbul, Remotion)'};
const COUNTER: Record<string, string> = {write: 'runWrite', act: 'runAct', voice: 'runVoice'};

export const Production: React.FC<Props> = (props) => {
	const t = useCurrentFrame() / FPS;
	const st = props.state;
	if (!st || st.error) {
		return <AbsoluteFill style={{background: C.surface, color: C.ink, fontFamily, padding: 60, fontSize: 32}}>{st?.error ?? 'Loading…'}</AbsoluteFill>;
	}
	const voiced = st.edl?.voices?.filter((v: any) => v.text) ?? [];
	const nowIdx = voiced.findIndex((v: any) => v.start <= t && t <= v.start + v.dur + 0.3);
	return (
		<AbsoluteFill style={{background: C.surface, color: C.ink, fontFamily, flexDirection: 'row'}}>
			{st.edl ? <Tracks edl={st.edl} /> : null}
			<div style={{width: '38%', padding: 48, borderRight: `1px solid ${C.line}`, background: C.card, display: 'flex', flexDirection: 'column', gap: 22}}>
				<div style={{fontFamily: FONT.bnDisplay, fontSize: 44, fontWeight: 500, color: C.ink}}>{st.title}</div>
				<div style={{fontSize: 26}}>দৃশ্য {st.scene}: {st.scene_title} · first {st.lines} lines</div>
				{['write', 'act', 'voice'].map((k) => {
					const s = st.stages[k];
					return (
						<div key={k} style={{border: `1px solid ${s.done ? C.indigo300 : C.line}`, padding: '16px 20px', borderRadius: 22, background: s.done ? C.indigo50 : C.surface2}}>
							<div style={{fontSize: 26, fontWeight: 500}}>{s.done ? '✓ ' : ''}{STAGE_NAMES[k]}</div>
							<div style={{fontSize: 20, opacity: 0.85, marginTop: 4}}>
								{s.done ? `done · ₹${(s.cost ?? 0).toFixed(2)}`
									: !s.ready ? 'waiting for the previous stage'
									: `estimate ₹${(s.estimate ?? 0).toFixed(2)} · set ${COUNTER[k]} to ${s.used + 1} to approve`}
							</div>
							{k === 'write' && s.review?.fidelity ? <div style={{fontSize: 18, opacity: 0.7}}>Gemini: fidelity {s.review.fidelity}/10 · Bengali {s.review.bengali}/10</div> : null}
						</div>
					);
				})}
				<div style={{fontSize: 20, opacity: 0.8, marginTop: 'auto'}}>Credits left ₹{st.credits.remaining} · today ₹{st.credits.spent_today} of ₹{st.credits.allowance} · cap per run ₹{props.costCap}</div>
				{st.message ? <div style={{fontSize: 20, color: red}}>{st.message}</div> : null}
			</div>
			<div style={{width: '62%', padding: 48, overflow: 'hidden', display: 'flex', flexDirection: 'column', gap: 14}}>
				{st.script.length === 0 ? <div style={{fontSize: 28, opacity: 0.7}}>No script yet. Approve “Write” to let GLM 5.3 write this scene from the original story.</div> : null}
				{st.script.map((l: any, i: number) => {
					const live = voiced[nowIdx]?.text === l.text;
					const marks = [l.emotion, ...Object.values(l.marks ?? {})].join(' · ');
					return (
						<div key={i} style={{opacity: nowIdx >= 0 && !live ? 0.45 : 1, borderLeft: live ? `6px solid ${red}` : '6px solid transparent', paddingLeft: 14}}>
							<div style={{fontFamily: FONT.mono, fontSize: 17, color: C.indigo800}}>{l.name} · {marks}{l.pause ? ` · pause ${l.pause}` : ''}{l.note ? ` · “${l.note}”` : ''}</div>
							<div style={{fontSize: 27, lineHeight: 1.35}}>{l.text}</div>
						</div>
					);
				})}
			</div>
		</AbsoluteFill>
	);
};
