import React from 'react';
import {Composition} from 'remotion';
import edl from '../public/edl.json';
import {Soundtrack} from './Soundtrack';

export const RemotionRoot: React.FC = () => (
	<Composition id="Soundtrack" component={Soundtrack} durationInFrames={Math.ceil(edl.duration * edl.fps)}
		fps={edl.fps} width={1280} height={720} />
);
