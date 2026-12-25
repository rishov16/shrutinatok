// Every clip of an edit decision list as a named track; music and ambience volume as code.
import React from 'react';
import {Html5Audio, Sequence, staticFile} from 'remotion';
import {Change, fadeGain, levelAt, speechDuck} from '../mixing';

export const Tracks: React.FC<{edl: any}> = ({edl}) => {
	const fps = edl.fps;
	const fr = (t: number) => Math.round(t * fps);
	const len = (d: number) => Math.max(1, fr(d));
	const speech = edl.speech as [number, number][];
	return (
		<>
			{edl.music.map((m: any, i: number) => (
				<Sequence key={`m${i}`} name={`music · ${m.label}`} from={fr(m.start)} durationInFrames={len(m.dur)} layout="none">
					<Html5Audio src={staticFile(m.src)} volume={(f) => {
						const tr = f / fps;
						return fadeGain(tr, m.dur, m.fadeIn, m.fadeOut) * levelAt(m.changes as Change[], m.start, tr) *
							speechDuck(m.start + tr, edl.duck.music, speech);
					}} />
				</Sequence>
			))}
			{edl.loops.map((l: any, i: number) => (
				<Sequence key={`l${i}`} name={`ambience · ${l.label}`} from={fr(l.start)} durationInFrames={len(l.dur)} layout="none">
					<Html5Audio src={staticFile(l.src)} volume={(f) => {
						const tr = f / fps;
						return l.gain * fadeGain(tr, l.dur, 1.0, l.fade) * speechDuck(l.start + tr, edl.duck.loops, speech);
					}} />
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
				<Sequence key={`v${i}`} name={v.text ? `${v.name}: ${v.text.slice(0, 28)}…` : v.label}
					from={fr(v.start)} durationInFrames={len(v.dur)} layout="none">
					<Html5Audio src={staticFile(v.src)} />
				</Sequence>
			))}
		</>
	);
};
