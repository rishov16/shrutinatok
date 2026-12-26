// Thumbnail for the README: the village at dusk, a light title card and a play button.
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {Scene} from './DramaVideo';
import {C, Eyebrow, FONT, Pill, POWERED, Ripple} from './brand';

export const Poster: React.FC = () => (
	<AbsoluteFill>
		<Scene t={14} total={60} flame={0.85} />
		<div style={{position: 'absolute', left: 96, top: 205, padding: '56px 64px 60px', borderRadius: 36,
			background: C.surface, border: `1px solid ${C.line}`, boxShadow: '0 30px 90px rgba(13,13,82,0.45)'}}>
			<Ripple width={200} color={C.indigo300} />
			<div style={{marginTop: 22}}><Eyebrow size={24}>An audio drama · <span style={{fontFamily: FONT.bnDisplay, letterSpacing: 0}}>শ্রুতি নাটক</span></Eyebrow></div>
			<div style={{fontFamily: FONT.bnDisplay, fontSize: 132, fontWeight: 500, color: C.ink, lineHeight: 1.12, marginTop: 18}}>পোস্টমাস্টার</div>
			<div style={{fontFamily: FONT.bnDisplay, fontSize: 46, color: C.muted, marginTop: 4}}>রবীন্দ্রনাথ ঠাকুর</div>
			<div style={{display: 'flex', gap: 16, marginTop: 44}}>
				<Pill dark size={30}>▶&nbsp; Watch scene 1 · 1:06</Pill>
				<Pill size={30}>{POWERED}</Pill>
			</div>
		</div>
		<div style={{position: 'absolute', left: 1060, top: 430, width: 210, height: 210, borderRadius: '50%', background: 'rgba(252,252,252,0.96)',
			display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 20px 70px rgba(13,13,82,0.5)'}}>
			<svg width="92" height="92" viewBox="0 0 100 100"><polygon points="34,20 34,80 84,50" fill={C.button} /></svg>
		</div>
	</AbsoluteFill>
);
