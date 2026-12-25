// The mixing rules, as code. Remotion calls these every frame to set each track's volume.
// Same behaviour as drama/mix.py: music and ambience duck under speech, fades are squared ramps,
// music level changes (swells, ducks) are piecewise-linear.
import edl from '../public/edl.json';

export type Change = [number, number, number]; // [time (s), level, ramp (s)]

const sq = (x: number) => x * x;

/** 1 when nobody speaks, `duck` while someone speaks, with ~0.3 s ramps around each line. */
export const speechDuck = (t: number, duck: number): number => {
	let m = 0;
	for (const [s, e] of edl.speech as [number, number][]) {
		let d = 0;
		if (t >= s - 0.45 && t <= e + 0.55) {
			if (t < s - 0.15) d = (t - (s - 0.45)) / 0.3;
			else if (t > e + 0.25) d = 1 - (t - (e + 0.25)) / 0.3;
			else d = 1;
		}
		if (d > m) m = d;
	}
	return 1 - (1 - duck) * Math.min(1, Math.max(0, m));
};

/** Music level at `tRel` seconds into a cue, from its list of changes. */
export const levelAt = (changes: Change[], start: number, tRel: number): number => {
	const times = [0];
	const levels = [changes[0][1]];
	for (const [at, lvl, ramp] of changes.slice(1)) {
		const rel = Math.max(at - start, times[times.length - 1]);
		times.push(rel, rel + ramp);
		levels.push(levels[levels.length - 1], lvl);
	}
	if (tRel <= times[0]) return levels[0];
	for (let i = 1; i < times.length; i++) {
		if (tRel <= times[i]) {
			const span = times[i] - times[i - 1];
			const k = span > 0 ? (tRel - times[i - 1]) / span : 1;
			return levels[i - 1] + (levels[i] - levels[i - 1]) * k;
		}
	}
	return levels[levels.length - 1];
};

/** Fade in over `fin` and out over the last `fout` seconds of a `dur`-second clip. */
export const fadeGain = (tRel: number, dur: number, fin: number, fout: number): number => {
	let g = 1;
	if (fin > 0 && tRel < fin) g *= sq(Math.max(0, tRel / fin));
	if (fout > 0 && tRel > dur - fout) g *= sq(Math.max(0, (dur - tRel) / fout));
	return g;
};
