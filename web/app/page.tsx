'use client';
import {useEffect, useRef, useState} from 'react';
import {useRouter} from 'next/navigation';
import {api, Budget, Durations, Example, follow, Job, Upload} from '@/lib/api';
import {Footer, Gemini, Header} from './chrome';

const STEPS: {n: string; title: string; text: string; by: ('sarvam' | 'gemini' | 'remotion')[]}[] = [
	{n: '01', title: 'Plan', text: 'Read, split into episodes, every scene sized to your length', by: ['sarvam', 'gemini']},
	{n: '02', title: 'Write & direct', text: 'From the original, every phrase cued like a stage actor', by: ['gemini']},
	{n: '03', title: 'Cast & sound', text: 'Auditions once per story; Bimal narrates; sound by ear', by: ['sarvam', 'gemini']},
	{n: '04', title: 'Voice & edit', text: 'Every phrase voiced, placed in the scene, mixed as code', by: ['sarvam', 'remotion']},
	{n: '05', title: 'Final check', text: 'Measured against Hindi and Odia storytellers, then heard', by: ['sarvam', 'gemini']},
];

function Logos({by}: {by: ('sarvam' | 'gemini' | 'remotion')[]}) {
	return (
		<div className="logos">
			{by.map((b, i) => (
				<span key={b} style={{display: 'contents'}}>
					{i ? <span className="sep" /> : null}
					{b === 'sarvam' ? <img src="/logos/sarvam-wordmark-black.svg" alt="Sarvam AI" style={{height: 13}} />
						: b === 'remotion' ? <img src="/logos/remotion-logo.png" alt="Remotion" style={{height: 17}} /> : <Gemini size={16} />}
				</span>
			))}
		</div>
	);
}

export default function Home() {
	const router = useRouter();
	const [tab, setTab] = useState<'upload' | 'paste'>('upload');
	const [text, setText] = useState('');
	const [file, setFile] = useState<File | null>(null);
	const [over, setOver] = useState(false);
	const [up, setUp] = useState<Upload | null>(null);
	const [dur, setDur] = useState<Durations | null>(null);
	const [minutes, setMinutes] = useState<number | null>(null);
	const [rights, setRights] = useState(false);
	const [job, setJob] = useState<Job | null>(null);
	const [busy, setBusy] = useState(false);
	const [error, setError] = useState('');
	const [budget, setBudget] = useState<Budget | null>(null);
	const [examples, setExamples] = useState<Example[] | null>(null);
	const input = useRef<HTMLInputElement>(null);

	useEffect(() => {
		api.budget().then(setBudget).catch(() => {});
		api.examples().then(setExamples).catch(() => setExamples([]));
	}, []);

	const reset = () => { setUp(null); setDur(null); setMinutes(null); setJob(null); setError(''); };

	async function send() {
		setBusy(true); setError(''); reset();
		try {
			const form = new FormData();
			if (tab === 'upload' && file) form.append('file', file); else form.append('text', text);
			const u = await api.upload(form);
			setUp(u);
			if (u.read) { setDur(u); setMinutes(u.recommended); }
		} catch (e: any) { setError(e.message); } finally { setBusy(false); }
	}

	async function read() {
		if (!up) return;
		setBusy(true); setError('');
		try {
			const done = await follow(await api.read(up.upload), setJob);
			if (done.state === 'error') throw new Error(done.message);
			setDur(done.result); setMinutes(done.result.recommended); setJob(null);
		} catch (e: any) { setError(e.message); } finally { setBusy(false); }
	}

	async function plan() {
		if (!up || !minutes) return;
		setBusy(true); setError('');
		try {
			const form = new FormData();
			form.append('upload', up.upload); form.append('minutes', String(minutes)); form.append('rights', String(rights));
			const {project, job: j} = await api.plan(form);
			setJob(j);
			const done = await follow(j, setJob);
			if (done.state === 'error') throw new Error(done.message);
			router.push(`/p/${project}`);
		} catch (e: any) { setError(e.message); setBusy(false); }
	}

	const ready = tab === 'upload' ? !!file : text.trim().length > 40;

	return (
		<main className="page">
			<div className="sun" />
			<Header />
			<section className="wrap hero">
				<span className="mono eyebrow">Audio drama from any Bengali story</span>
				<h1 className="display">Any story, performed.<span className="bn">যে কোনো বাংলা গল্প, শ্রুতি নাটকে</span></h1>
				<p>Upload a Bengali story, from a short story to a novel. It is planned into episodes, written and directed from the original, cast at auditions and performed with Sarvam&apos;s Bengali voices.</p>
			</section>

			<section className="wrap">
				<div className="card start">
					<div className="tabs">
						<button className={`pill ${tab === 'upload' ? 'on' : ''}`} onClick={() => { setTab('upload'); reset(); }}>Upload a file</button>
						<button className={`pill ${tab === 'paste' ? 'on' : ''}`} onClick={() => { setTab('paste'); reset(); }}>Paste the text</button>
					</div>
					{tab === 'upload' ? (
						<div className={`drop ${over ? 'over' : ''}`} onClick={() => input.current?.click()}
							onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
							onDrop={(e) => { e.preventDefault(); setOver(false); if (e.dataTransfer.files[0]) { setFile(e.dataTransfer.files[0]); reset(); } }}>
							<input ref={input} type="file" hidden accept=".txt,.md,.docx,.pdf,.jpg,.jpeg,.png"
								onChange={(e) => { setFile(e.target.files?.[0] || null); reset(); }} />
							<div className="big">{file ? file.name : 'Drop your story here'}</div>
							<small>{file ? `${(file.size / 1024).toFixed(0)} KB · click to choose another` : 'Text, Word, PDF (up to 100 pages) or photos of pages'}</small>
						</div>
					) : (
						<textarea placeholder="এখানে গল্পটি লিখুন বা পেস্ট করুন…" value={text} onChange={(e) => { setText(e.target.value); reset(); }} />
					)}

					{!up ? (
						<div className="actions">
							<span className="note">Text is read free; scanned pages are read by Sarvam Vision.</span>
							<button className="btn" disabled={!ready || busy} onClick={send}>{busy ? 'Reading…' : 'Continue'}</button>
						</div>
					) : null}

					{up && !up.read && !dur ? (
						<div className="step">
							<h3>Read the pages</h3>
							<p className="hint">{up.pages} page{up.pages === 1 ? '' : 's'} · Sarvam Vision reads them for about ₹{up.reading_cost.toFixed(2)}.</p>
							<button className="btn" disabled={busy} onClick={read}>{busy ? 'Reading…' : 'Read the story'}</button>
						</div>
					) : null}

					{dur ? (
						<div className="step">
							<h3>How long should the drama be?</h3>
							<p className="hint">
								{dur.chars.toLocaleString()} characters · {dur.episodes} episode{dur.episodes === 1 ? '' : 's'} · its natural length is about {Math.max(5, Math.round(dur.natural_minutes))} minutes.
								{dur.trimmed ? ' The first twelve chapters are used, so every episode gets at least five minutes.' : ''}
							</p>
							<div className="row">
								{dur.options.map((m) => (
									<button key={m} className={`pill ${minutes === m ? 'on' : ''}`} onClick={() => setMinutes(m)}>
										{m} min{m === dur.recommended ? <span className="chip">suggested</span> : null}
									</button>
								))}
							</div>
							<label className="check">
								<input type="checkbox" checked={rights} onChange={(e) => setRights(e.target.checked)} />
								<span>This story is public domain, or I have the rights to it.</span>
							</label>
							<div className="actions">
								<span className="note">Planning is free. You choose which episode to make next.</span>
								<button className="btn" disabled={!rights || !minutes || busy} onClick={plan}>{busy ? 'Planning…' : 'Plan the drama'}</button>
							</div>
						</div>
					) : null}

					{job && (job.state === 'queued' || job.state === 'running') ? (
						<div className="progress">
							<div className="bar"><i style={{width: `${Math.max(4, job.progress * 100)}%`}} /></div>
							<div className="msg"><span>{job.state === 'queued' ? `Waiting for its turn${job.queued_behind ? ` (${job.queued_behind} ahead)` : ''}…` : job.message}</span><span>{Math.round(job.progress * 100)}%</span></div>
						</div>
					) : null}
					{error ? <div className="error">{error}</div> : null}
				</div>
				{budget ? <p className="fine">Public demo: up to ₹{budget.visitor_cap.toFixed(0)} a day per visitor, ₹{budget.daily_cap.toFixed(0)} shared. Today ₹{budget.today_left.toFixed(0)} is left.</p> : null}
			</section>

			<section className="wrap section" id="how">
				<div className="head"><span className="mono eyebrow">How it works</span><h2 className="display">A radio-drama company of AI agents</h2></div>
				<div className="steps">
					{STEPS.map((s) => (
						<div className="stepcol" key={s.n}>
							<div className="num mono">{s.n}</div>
							<h4>{s.title}</h4>
							<p>{s.text}</p>
							<Logos by={s.by} />
						</div>
					))}
				</div>
			</section>

			<section className="wrap section" id="examples">
				<div className="head"><span className="mono eyebrow">Examples</span><h2 className="display">Listen before you make one</h2></div>
				{examples && examples.length ? (
					<div className="examples">
						{examples.map((x) => (
							<div className="card example" key={x.audio}>
								<div className="mono" style={{color: 'var(--indigo900)'}}>{x.author} · {x.minutes} min</div>
								<h3 className="bn" style={{fontSize: 30, margin: '10px 0 6px', fontWeight: 500}}>{x.title}</h3>
								<p style={{margin: 0, color: 'var(--muted)', fontSize: 15}}>{x.blurb}</p>
								<audio controls preload="none" src={x.audio} />
							</div>
						))}
					</div>
				) : (
					<div className="empty">Finished examples will appear here soon.</div>
				)}
			</section>
			<Footer />
		</main>
	);
}
