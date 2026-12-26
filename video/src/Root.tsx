import React from 'react';
import {Composition} from 'remotion';
import edl from '../public/edl.json';
import {Soundtrack} from './Soundtrack';
import {DramaVideo, END_CARD} from './DramaVideo';
import {HowItWorks, HOW_SECONDS} from './HowItWorks';
import {Poster} from './Poster';
import {PipelineMap, MAP_W, MAP_H} from './PipelineMap';
import {DirectorsCut, calculateCutMetadata, cutSchema} from './DirectorsCut';
import {Edit, calculateEditMetadata, editSchema} from './Edit';
import {Production, calculateProductionMetadata, productionSchema} from './studio/Production';

export const RemotionRoot: React.FC = () => (
	<>
		<Composition id="Edit" component={Edit} schema={editSchema} calculateMetadata={calculateEditMetadata}
			durationInFrames={30} fps={30} width={320} height={180} defaultProps={{edlPath: 'edl.json'}} />
		<Composition id="Production" component={Production} schema={productionSchema}
			calculateMetadata={calculateProductionMetadata} durationInFrames={300} fps={30} width={1920} height={1080}
			defaultProps={{project: 'postmaster', scene: 1, lines: 8, runWrite: 0, runAct: 0, runVoice: 0, costCap: 2}} />
		<Composition id="DramaVideo" component={DramaVideo} durationInFrames={Math.ceil((edl.duration + END_CARD) * edl.fps)}
			fps={edl.fps} width={1920} height={1080} />
		<Composition id="HowItWorks" component={HowItWorks} durationInFrames={HOW_SECONDS * 30} fps={30} width={1920} height={1080} />
		<Composition id="Poster" component={Poster} durationInFrames={1} fps={30} width={1920} height={1080} />
		<Composition id="DirectorsCut" component={DirectorsCut} schema={cutSchema} calculateMetadata={calculateCutMetadata}
			durationInFrames={300} fps={30} width={1920} height={1080} defaultProps={{edlPath: 'hand/edl.json'}} />
		<Composition id="PipelineMap" component={PipelineMap} durationInFrames={1} fps={30} width={MAP_W} height={MAP_H} />
		<Composition id="Soundtrack" component={Soundtrack} durationInFrames={Math.ceil(edl.duration * edl.fps)}
			fps={edl.fps} width={1280} height={720} />
	</>
);
