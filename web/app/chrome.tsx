// The header and footer every page shares. Logos are the official files, unmodified.
import Link from 'next/link';

export function Gemini({size = 17}: {size?: number}) {
	return (
		<span className="gem" style={{fontSize: size * 0.95}}>
			<img src="/logos/gemini-sparkle.svg" alt="" style={{height: size, width: size}} />Gemini
		</span>
	);
}

export function Header() {
	return (
		<header className="wrap nav">
			<Link href="/" className="brand"><span className="bn">শ্রুতি নাটক</span><span className="en">Shruti Natok</span></Link>
			<nav className="navright">
				<a className="hide" href="/#how">How it works</a>
				<a className="hide" href="/#examples">Examples</a>
				<a href="https://github.com/rishov16/shrutinatok" target="_blank" rel="noreferrer">GitHub</a>
				<span className="powered hide">powered by <img src="/logos/sarvam-wordmark-black.svg" alt="Sarvam AI" /></span>
			</nav>
		</header>
	);
}

export function Footer() {
	return (
		<footer className="footer">
			<div className="wrap">
				<div className="built">
					<div><img src="/logos/sarvam-wordmark-black.svg" alt="Sarvam AI" /><span className="mono">Vision · Bulbul · Sarvam 105B</span></div>
					<div><Gemini size={26} /><span className="mono">plans · writes · listens</span></div>
					<div><img src="/logos/remotion-logo.png" alt="Remotion" style={{height: 30}} /><span className="mono">edits and renders</span></div>
				</div>
				<p className="fine">
					Shruti Natok · made for the Sarvam Year-End Hackathon. The Sarvam, Gemini and Remotion logos are trademarks of their owners,
					shown to credit what this is built with. Upload only stories that are public domain or yours to use.
				</p>
			</div>
		</footer>
	);
}
