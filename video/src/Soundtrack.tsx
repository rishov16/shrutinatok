// Remotion as the editor: every clip from the EDL becomes a named track on the timeline.
// Voices, breaths and sounds play at their baked levels; music and ambience get their
// volume from the mixing rules every frame (ducking under speech, swells, fades).
import React from 'react';
import {AbsoluteFill, Html5Audio, Sequence, staticFile, useCurrentFrame} from 'remotion';
import edl from '../public/edl.json';
import {Change, fadeGain, levelAt, speechDuck} from './mixing';
import {C, FONT, ROLE, SunHalo} from './brand';

const fontFamily = FONT.bn;
const fps = edl.fps;
const fr = (t: number) => Math.round(t * fps);
const len = (d: number) => Math.max(1, fr(d));

const NowPlaying: React.FC = () => {
	const t = useCurrentFrame() / fps;
	const line = [...edl.voices].reverse().find((v: any) => v.text && v.start <= t && t <= v.start + v.dur + 0.4) as any;
	const chapter = [...edl.chapters].reverse().find((c) => c.t <= t);
	return (
		<AbsoluteFill style={{background: C.surface, color: C.ink, fontFamily, padding: 80, justifyContent: 'space-between', overflow: 'hidden'}}>
			<SunHalo x="50%" y={-260} size={900} />
			<div style={{position: 'relative', fontFamily: FONT.bnDisplay, fontSize: 34, color: C.indigo900}}>{edl.title} · {chapter?.title}</div>
			{line ? (
				<div>
					<div style={{fontSize: 30, color: ROLE[line.speaker] ?? C.indigo700, marginBottom: 12}}>{line.name} · {line.emotion}{line.pos === 'far' ? ' · দূর থেকে' : ''}</div>
					<div style={{fontSize: 52, lineHeight: 1.35}}>{line.text}</div>
				</div>
			) : <div />}
			<div style={{fontFamily: FONT.mono, fontSize: 22, color: C.muted}}>{t.toFixed(1)} s / {edl.duration.toFixed(1)} s</div>
		</AbsoluteFill>
	);
};

export const Soundtrack: React.FC = () => (
	<AbsoluteFill>
		{edl.music.map((m: any, i: number) => (
			<Sequence key={`m${i}`} name={`music · ${m.label}`} from={fr(m.start)} durationInFrames={len(m.dur)} layout="none">
				<Html5Audio
					src={staticFile(m.src)}
					volume={(f) => {
						const tr = f / fps;
						return fadeGain(tr, m.dur, m.fadeIn, m.fadeOut) * levelAt(m.changes as Change[], m.start, tr) *
							speechDuck(m.start + tr, edl.duck.music, edl.speech as [number, number][]);
					}}
				/>
			</Sequence>
		))}
		{edl.loops.map((l: any, i: number) => (
			<Sequence key={`l${i}`} name={`ambience · ${l.label}`} from={fr(l.start)} durationInFrames={len(l.dur)} layout="none">
				<Html5Audio
					src={staticFile(l.src)}
					volume={(f) => {
						const tr = f / fps;
						return l.gain * fadeGain(tr, l.dur, 1.0, l.fade) * speechDuck(l.start + tr, edl.duck.loops, edl.speech as [number, number][]);
					}}
				/>
			</Sequence>
		))}
		{edl.roomtone.map((r: any, i: number) => (
			<Sequence key={`r${i}`} name="room tone" from={fr(r.start)} durationInFrames={len(r.dur)} layout="none">
				<Html5Audio src={staticFile(r.src)} />
			</Sequence>
		))}
		{edl.sfx.map((s: any, i: number) => (
			<Sequence key={`s${i}`} name={`sound · ${s.label}`} from={fr(s.start)} durationInFrames={len(s.dur)} layout="none">
				<Html5Audio src={staticFile(s.src)} />
			</Sequence>
		))}
		{edl.voices.map((v: any, i: number) => (
			<Sequence key={`v${i}`} name={v.text ? `${v.name}: ${v.text.slice(0, 28)}…` : v.label} from={fr(v.start)} durationInFrames={len(v.dur)} layout="none">
				<Html5Audio src={staticFile(v.src)} />
			</Sequence>
		))}
		<NowPlaying />
	</AbsoluteFill>
);
