// Thumbnail for the README: the village scene, the title and a play button.
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {loadFont as loadTitle} from '@remotion/google-fonts/AnekBangla';
import {loadFont as loadBody} from '@remotion/google-fonts/HindSiliguri';
import {Scene} from './DramaVideo';

const {fontFamily: titleFont} = loadTitle();
const {fontFamily: bodyFont} = loadBody();

export const Poster: React.FC = () => (
	<AbsoluteFill>
		<Scene t={14} total={60} flame={0.85} />
		<AbsoluteFill style={{background: 'linear-gradient(90deg, rgba(10,6,16,0.82) 0%, rgba(10,6,16,0.35) 55%, rgba(10,6,16,0) 100%)'}} />
		<div style={{position: 'absolute', left: 110, top: 300}}>
			<div style={{fontFamily: titleFont, fontSize: 150, fontWeight: 800, color: '#fbefd0', lineHeight: 1}}>পোস্টমাস্টার</div>
			<div style={{fontFamily: titleFont, fontSize: 52, color: '#ff8a91', marginTop: 20}}>রবীন্দ্রনাথ ঠাকুর · শ্রুতি নাটক</div>
			<div style={{fontFamily: bodyFont, fontSize: 38, color: '#e8dccf', marginTop: 34}}>Scene 1, opening · audio drama with captions · 1:06</div>
		</div>
		<div style={{position: 'absolute', right: 300, top: 400, width: 250, height: 250, borderRadius: '50%', background: 'rgba(179,0,27,0.92)',
			display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 12px 50px rgba(0,0,0,0.5)'}}>
			<svg width="110" height="110" viewBox="0 0 100 100"><polygon points="32,20 32,80 82,50" fill="#fff" /></svg>
		</div>
	</AbsoluteFill>
);
