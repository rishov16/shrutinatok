// The Shruti Natok API (api.py, on Hugging Face Spaces). Every request carries a visitor id, used only
// for the public spending caps.
export const API = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace(/\/$/, '');

export function visitor(): string {
	if (typeof window === 'undefined') return 'server';
	let v = localStorage.getItem('shruti-visitor');
	if (!v) {
		v = crypto.randomUUID();
		localStorage.setItem('shruti-visitor', v);
	}
	return v;
}

async function call<T>(path: string, init: RequestInit = {}): Promise<T> {
	const r = await fetch(`${API}${path}`, {...init, headers: {...(init.headers || {}), 'x-visitor': visitor()}});
	const body = await r.json().catch(() => ({}));
	if (!r.ok) throw new Error(body.detail || `Something went wrong (${r.status}).`);
	return body as T;
}

export type Durations = {chars: number; episodes: number; chapters: number; options: number[]; recommended: number;
	natural_minutes: number; trimmed: boolean};
export type Upload = {upload: string; read: true} & Durations | {upload: string; read: false; reading_cost: number; pages: number; file: string};
export type Job = {id: string; kind: string; state: 'queued' | 'running' | 'done' | 'error'; progress: number; message: string;
	queued_behind?: number; result?: any; spent?: number};
export type Scene = {n: number; title: string; purpose: string; minutes: number};
export type Episode = {n: number; title: string; minutes: number; scenes: Scene[]; cost: number | null; made: boolean};
export type Project = {project: string; title: string; author: string; total_minutes: number; episodes: Episode[]};
export type Budget = {visitor_left: number; today_left: number; visitor_cap: number; daily_cap: number};
export type Example = {title: string; author: string; blurb: string; audio: string; minutes: number; cover?: string};

export const api = {
	upload: (form: FormData) => call<Upload>('/api/upload', {method: 'POST', body: form}),
	read: (uid: string) => call<Job>(`/api/upload/${uid}/read`, {method: 'POST'}),
	plan: (form: FormData) => call<{project: string; job: Job}>('/api/projects', {method: 'POST', body: form}),
	project: (pid: string) => call<Project>(`/api/projects/${pid}`),
	make: (pid: string, ep: number) => call<{job?: Job; made?: boolean}>(`/api/projects/${pid}/episodes/${ep}/make`, {method: 'POST'}),
	job: (id: string) => call<Job>(`/api/jobs/${id}`),
	budget: () => call<Budget>('/api/budget'),
	examples: () => call<Example[]>('/api/examples'),
	audio: (pid: string, ep: number) => `${API}/api/projects/${pid}/episodes/${ep}/audio`,
};

export async function follow(job: Job, onUpdate: (j: Job) => void): Promise<Job> {
	let j = job;
	while (j.state === 'queued' || j.state === 'running') {
		await new Promise((r) => setTimeout(r, 2000));
		j = await api.job(j.id);
		onUpdate(j);
	}
	return j;
}
