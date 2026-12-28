'use client';
import {use, useEffect, useState} from 'react';
import {api, Budget, follow, Job, Project} from '@/lib/api';
import {Footer, Header} from '../../chrome';

const bnDigits = (n: number | string) => String(n).replace(/[0-9]/g, (d) => '০১২৩৪৫৬৭৮৯'[Number(d)]);

export default function ProjectPage({params}: {params: Promise<{id: string}>}) {
	const {id} = use(params);
	const [project, setProject] = useState<Project | null>(null);
	const [budget, setBudget] = useState<Budget | null>(null);
	const [open, setOpen] = useState<number | null>(1);
	const [jobs, setJobs] = useState<Record<number, Job>>({});
	const [errors, setErrors] = useState<Record<number, string>>({});
	const [error, setError] = useState('');

	const load = () => api.project(id).then(setProject).catch((e) => setError(e.message));
	useEffect(() => { load(); api.budget().then(setBudget).catch(() => {}); }, [id]);

	async function make(ep: number) {
		setErrors((x) => ({...x, [ep]: ''}));
		try {
			const r = await api.make(id, ep);
			if (r.job) {
				setJobs((x) => ({...x, [ep]: r.job!}));
				const done = await follow(r.job, (j) => setJobs((x) => ({...x, [ep]: j})));
				if (done.state === 'error') throw new Error(done.message);
			}
			await load();
			api.budget().then(setBudget).catch(() => {});
		} catch (e: any) { setErrors((x) => ({...x, [ep]: e.message})); }
	}

	return (
		<main className="page">
			<div className="sun" />
			<Header />
			{error ? <div className="wrap"><div className="error">{error}</div></div> : null}
			{project ? (
				<>
					<section className="wrap phead">
						<span className="mono eyebrow">Your drama · {project.episodes.length} episode{project.episodes.length === 1 ? '' : 's'} · {project.total_minutes} min</span>
						<h1 className="bn">{project.title}</h1>
						{project.author ? <div className="meta bn" style={{fontSize: 22}}>{project.author}</div> : null}
						<p className="meta" style={{marginTop: 18}}>Choose an episode to make. Each one is written, cast, voiced, edited and checked behind the scenes.</p>
					</section>
					<section className="wrap eps">
						{project.episodes.map((e) => {
							const job = jobs[e.n];
							const running = job && (job.state === 'queued' || job.state === 'running');
							return (
								<article className="card ep" key={e.n}>
									<div className="top">
										<div className="epn mono" style={{letterSpacing: 0}}>{String(e.n).padStart(2, '0')}</div>
										<div>
											<h3 className="bn">{e.title}</h3>
											<div className="sub">{e.scenes.length} scenes · about {e.minutes} min</div>
										</div>
										<div className="right">
											{e.made ? <span className="chip">ready</span> : e.cost !== null ? <span className="chip warm">about ₹{e.cost.toFixed(2)}</span> : null}
											{!e.made ? (
												<button className="btn" disabled={!!running || (!!budget && e.cost !== null && e.cost > Math.min(budget.visitor_left, budget.today_left))}
													onClick={() => make(e.n)}>{running ? 'Making…' : 'Make this episode'}</button>
											) : null}
											<button className="btn ghost" onClick={() => setOpen(open === e.n ? null : e.n)}>{open === e.n ? 'Hide scenes' : 'Scenes'}</button>
										</div>
									</div>
									{running ? (
										<div className="progress">
											<div className="bar"><i style={{width: `${Math.max(4, job.progress * 100)}%`}} /></div>
											<div className="msg"><span>{job.state === 'queued' ? 'Waiting for its turn…' : job.message}</span><span>{Math.round(job.progress * 100)}%</span></div>
										</div>
									) : null}
									{!e.made && !running && budget && e.cost !== null && e.cost > Math.min(budget.visitor_left, budget.today_left) ? (
										<div className="note" style={{marginTop: 14}}>This episode needs about ₹{e.cost.toFixed(2)}, more than today&apos;s public limit allows (₹{Math.min(budget.visitor_left, budget.today_left).toFixed(2)}). Try a shorter story or length, or come back tomorrow.</div>
									) : null}
									{errors[e.n] ? <div className="error">{errors[e.n]}</div> : null}
									{e.made ? (
										<div className="player">
											<div className="mono" style={{color: 'var(--indigo900)'}}>Episode {e.n} · listen</div>
											<audio controls preload="metadata" src={api.audio(id, e.n)} />
										</div>
									) : null}
									{open === e.n ? (
										<ul className="scenes">
											{e.scenes.map((s) => (
												<li key={s.n}><span className="n mono" style={{letterSpacing: 0}}>{bnDigits(s.n)}</span>
													<div className="t"><b className="bn">{s.title}</b> <span className="mono" style={{fontSize: 11, color: 'var(--muted)'}}>· {s.minutes} min</span>
														<span className="p">{s.purpose}</span></div></li>
											))}
										</ul>
									) : null}
								</article>
							);
						})}
					</section>
					{budget ? <p className="fine">You have ₹{budget.visitor_left.toFixed(2)} left today · ₹{budget.today_left.toFixed(0)} of the shared ₹{budget.daily_cap.toFixed(0)} is left.</p> : null}
				</>
			) : !error ? <div className="wrap phead"><p className="meta">Loading…</p></div> : null}
			<Footer />
		</main>
	);
}
