// The default editor: assembles and mixes any drama from its edit decision list.
// Rendered from Python (drama/remotion.py) with --props '{"edlPath": "jobs/<id>/edl.json"}'.
import React from 'react';
import {AbsoluteFill, CalculateMetadataFunction, staticFile} from 'remotion';
import {z} from 'zod';
import {Tracks} from './studio/Tracks';

export const editSchema = z.object({edlPath: z.string(), edl: z.any().optional()});
type Props = z.infer<typeof editSchema>;

export const calculateEditMetadata: CalculateMetadataFunction<Props> = async ({props}) => {
	const edl = await (await fetch(staticFile(props.edlPath))).json();
	return {props: {...props, edl}, durationInFrames: Math.max(1, Math.ceil(edl.duration * edl.fps)), fps: edl.fps};
};

export const Edit: React.FC<Props> = ({edl}) => (
	<AbsoluteFill style={{background: '#000'}}>{edl ? <Tracks edl={edl} /> : null}</AbsoluteFill>
);
